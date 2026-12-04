import logging
import sys
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field
from sqlmodel import Session

from backend.pipeline.stage1_intent import extract_intent
from backend.pipeline.stage2_design import generate_design
from backend.pipeline.stage3_schemas import enrich_schemas
from backend.pipeline.stage4_validator import check_consistency
from backend.pipeline.stage5_assembly import assemble_final
from backend.llm.client import get_llm_client
from backend.database import get_session, init_db
from backend import config
from backend.routes.auth import router as auth_router
from backend.routes.blueprints import MAX_ID, router as blueprints_router
from backend.routes.projects import router as projects_router
from backend.dependencies import AuthContext, check_csrf, get_optional_auth, verify_origin
from backend.services import blueprint_service, project_service

# Shared LLM client (factory inspects env)
try:
    llm_client = get_llm_client()
except Exception:
    llm_client = None

# In-memory store for blueprints generated without login (keyed by spec_id).
# Blueprints of logged-in users live only in SQLite, where ownership is checked.
# It keeps only the newest entries so it cannot grow without limit.
MAX_CACHED_SPECS = 200
_spec_store: "OrderedDict[str, dict]" = OrderedDict()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Check settings and create tables before the server handles requests."""
    config.validate_auth_settings()
    init_db()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="AI Requirement-to-Software BluePrint Generator",
    description="AI-Powered Application Architecture & Blueprint Generator",
    version="2.0.0",
    contact={
        "name": "AI Requirement-to-Software BluePrint Generator",
        "url": "https://github.com/your-username/AI Requirement-to-Software BluePrint Generator",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    openapi_tags=[
        {"name": "auth", "description": "Accounts and login sessions"},
        {"name": "projects", "description": "A user's projects"},
        {"name": "blueprints", "description": "A user's saved blueprint history"},
        {"name": "pipeline", "description": "Core generation pipeline endpoints"},
        {"name": "export", "description": "Export generated specifications"},
        {"name": "health", "description": "Service health check"},
    ],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Project-Id", "X-Blueprint-Id"],
)


app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(blueprints_router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError):
    """Keep submitted values, such as passwords, out of auth error responses."""
    if not request.url.path.startswith("/auth"):
        return await request_validation_exception_handler(request, error)
    details = [
        {"loc": list(item["loc"]), "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


class CompileRequest(BaseModel):
    prompt: str
    # Used only when logged in.
    project_name: Optional[str] = Field(default=None, max_length=200)
    project_id: Optional[int] = Field(default=None, ge=1, le=MAX_ID)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "AI Requirement-to-Software BluePrint Generator", "version": "2.0.0"}


# ---------------------------------------------------------------------------
# Core pipeline
# ---------------------------------------------------------------------------
@app.post("/compile/full", tags=["pipeline"])
def compile_full(
    req: CompileRequest,
    request: Request,
    response: Response,
    auth: Optional[AuthContext] = Depends(get_optional_auth),
    x_csrf_token: Optional[str] = Header(default=None, alias=config.CSRF_HEADER_NAME),
    db: Session = Depends(get_session),
):
    """Run the full 5-stage AI Requirement-to-Software BluePrint Generator pipeline and return a complete blueprint.

    Logged-in users (with a CSRF token) also have the result saved to their
    history; the new ids are returned in the X-Project-Id and X-Blueprint-Id
    headers. Without login the result is only cached in memory.
    """
    user_id = None
    if auth is None:
        if request.cookies.get(config.AUTH_COOKIE_NAME):
            # Never silently skip saving for someone who thinks they are logged in.
            raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
        if req.project_id is not None:
            raise HTTPException(status_code=401, detail="Log in to add to a project.")
    else:
        verify_origin(request)
        check_csrf(auth, x_csrf_token)
        user_id = auth.user.id
        if req.project_id is not None:
            project = project_service.get_project(db, user_id, req.project_id)
            if project is None:
                raise HTTPException(status_code=404, detail="Project not found.")
            if project.original_requirement.strip() != req.prompt.strip():
                raise HTTPException(
                    status_code=409,
                    detail="The requirement differs from this project's. Create a new project for it.",
                )

    try:
        intent = extract_intent(req.prompt, llm_client=llm_client)
        design = generate_design(intent, llm_client=llm_client)
        design = enrich_schemas(design, llm_client=llm_client)
        validation = check_consistency(intent, design)
        final = assemble_final(intent, design, validation)
        result = final.model_dump(mode="json")
    except Exception:
        # Details go to the server log, not to the client.
        logger.exception("Blueprint generation failed")
        raise HTTPException(status_code=500, detail="Blueprint generation failed. Please try again.")

    if user_id is None:
        # Cache for export
        _spec_store[final.spec_id] = result
        while len(_spec_store) > MAX_CACHED_SPECS:
            _spec_store.popitem(last=False)
        return result

    try:
        project_id, blueprint_id = blueprint_service.save_blueprint(
            db, user_id, req.prompt, result, req.project_id, req.project_name
        )
    except blueprint_service.ProjectUnavailable:
        raise HTTPException(status_code=404, detail="Project not found.")
    response.headers["X-Project-Id"] = str(project_id)
    response.headers["X-Blueprint-Id"] = str(blueprint_id)
    return result


# ---------------------------------------------------------------------------
# Export endpoints
# ---------------------------------------------------------------------------
def _find_spec(spec_id: str, auth: Optional[AuthContext], db: Session) -> dict:
    """Look in the anonymous cache, then in the logged-in user's saved history."""
    spec = _spec_store.get(spec_id)
    if not spec and auth is not None:
        spec = blueprint_service.find_content_by_spec_id(db, auth.user.id, spec_id)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Spec '{spec_id}' not found. Generate first via POST /compile/full.")
    return spec


@app.get("/export/json/{spec_id}", tags=["export"])
def export_json(
    spec_id: str,
    auth: Optional[AuthContext] = Depends(get_optional_auth),
    db: Session = Depends(get_session),
):
    """Export a previously generated specification as JSON."""
    return _find_spec(spec_id, auth, db)


@app.get("/export/markdown/{spec_id}", tags=["export"], response_class=PlainTextResponse)
def export_markdown(
    spec_id: str,
    auth: Optional[AuthContext] = Depends(get_optional_auth),
    db: Session = Depends(get_session),
):
    """Export a previously generated specification as a Markdown document."""
    spec = _find_spec(spec_id, auth, db)
    return PlainTextResponse(content=_spec_to_markdown(spec), media_type="text/markdown")


def _spec_to_markdown(spec: dict) -> str:
    """Convert a FinalAppConfig dict into a readable Markdown document."""
    intent = spec.get("intent", {})
    design = spec.get("design", {})
    validation = spec.get("validation", {})
    generated_at = spec.get("generated_at", "")
    spec_id = spec.get("spec_id", "")

    lines = []

    # Header
    lines.append(f"# {intent.get('app_name', 'AI Requirement-to-Software BluePrint Generator')} — Application Blueprint")
    lines.append(f"\n> Generated by **AI Requirement-to-Software BluePrint Generator** · `{spec_id}` · {generated_at}\n")

    # Intent
    lines.append("## Intent\n")
    lines.append(f"| Field | Value |")
    lines.append(f"|---|---|")
    lines.append(f"| App Name | {intent.get('app_name', '')} |")
    lines.append(f"| App Type | {intent.get('app_type', '')} |")
    lines.append(f"| Target Users | {intent.get('target_users', '')} |")
    lines.append(f"| Auth Required | {intent.get('auth_required', False)} |")
    lines.append(f"| Generated At | {generated_at} |\n")

    lines.append(f"**Core Features:** {', '.join(intent.get('core_features', []))}\n")
    lines.append(f"**User Roles:** {', '.join(intent.get('user_roles', []))}\n")
    lines.append(f"**Data Entities:** {', '.join(intent.get('data_entities', []))}\n")

    # NFRs
    nfrs = intent.get("non_functional_requirements", {})
    if nfrs:
        lines.append("## Non-Functional Requirements\n")
        for category, items in nfrs.items():
            if items:
                lines.append(f"**{category.replace('_', ' ').title()}:** {', '.join(items)}\n")

    # Architecture
    arch = intent.get("architecture_recommendations", {})
    if arch:
        lines.append("## Architecture Recommendations\n")
        lines.append("| Layer | Technology |")
        lines.append("|---|---|")
        for k, v in arch.items():
            lines.append(f"| {k.replace('_', ' ').title()} | {v} |")
        lines.append("")

    # Deployment
    deploy = intent.get("deployment_recommendations", {})
    if deploy:
        lines.append("## Deployment Recommendations\n")
        lines.append("| Layer | Platform |")
        lines.append("|---|---|")
        for k, v in deploy.items():
            lines.append(f"| {k.replace('_', ' ').title()} | {v} |")
        lines.append("")

    # Database Schema
    tables = design.get("db_tables", [])
    if tables:
        lines.append(f"## Database Schema ({len(tables)} tables)\n")
        for table in tables:
            lines.append(f"### {table['name'].replace('_', ' ').title()}\n")
            lines.append("| Field | Type | Required | Unique |")
            lines.append("|---|---|---|---|")
            for f in table.get("fields", []):
                lines.append(f"| {f['name']} | {f['type']} | {f['required']} | {f.get('unique', False)} |")
            lines.append("")

    # API Endpoints
    endpoints = design.get("api_endpoints", [])
    if endpoints:
        lines.append(f"## API Endpoints ({len(endpoints)} routes)\n")
        lines.append("| Method | Path | Description |")
        lines.append("|---|---|---|")
        for ep in endpoints:
            lines.append(f"| `{ep['method']}` | `{ep['path']}` | {ep['description']} |")
        lines.append("")

    # Relationships
    relationships = design.get("relationships", [])
    if relationships:
        lines.append(f"## Relationships ({len(relationships)} links)\n")
        lines.append("| Source | Field | Target | Type |")
        lines.append("|---|---|---|---|")
        for r in relationships:
            lines.append(f"| {r['source_table']} | {r['source_field']} | {r['target_table']} | {r['relation_type']} |")
        lines.append("")

    # Access Rules
    access_rules = design.get("access_rules", [])
    if access_rules:
        lines.append(f"## Access Control Rules ({len(access_rules)} rules)\n")
        lines.append("| Role | Resource | Actions |")
        lines.append("|---|---|---|")
        for rule in access_rules:
            lines.append(f"| {rule['role']} | {rule['resource']} | {', '.join(rule['actions'])} |")
        lines.append("")

    # Workflows
    workflows = design.get("workflows", [])
    if workflows:
        lines.append(f"## Application Workflows\n")
        for wf in workflows:
            lines.append(f"### {wf['name']}\n")
            lines.append(f"_{wf['description']}_\n")
            for step in wf.get("steps", []):
                lines.append(f"{step['step']}. **{step['name']}** ({step['actor']}): {step['description']}")
            lines.append("")

    # Validation
    lines.append("## Validation Report\n")
    score = validation.get("consistency_score", 0)
    breakdown = validation.get("score_breakdown", {})
    lines.append(f"**Overall Consistency Score: {score}%**\n")
    if breakdown:
        lines.append("| Metric | Score |")
        lines.append("|---|---|")
        for metric, val in breakdown.items():
            lines.append(f"| {metric.replace('_', ' ').title()} | {val}% |")
        lines.append("")
    lines.append(f"- Issues Found: {validation.get('issues_found', 0)}")
    lines.append(f"- Warnings Found: {validation.get('warnings_found', 0)}")
    lines.append(f"- Auto-fixes Applied: {validation.get('auto_fixes_applied', 0)}\n")

    return "\n".join(lines)
