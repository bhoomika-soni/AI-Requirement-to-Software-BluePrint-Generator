"""Blueprint history routes. Reading a blueprint never regenerates it."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlmodel import Session

from backend.database import get_session
from backend.dependencies import AuthContext, get_current_auth, require_csrf
from backend.models.database_models import Blueprint, Project
from backend.models.project_schemas import BlueprintDetail, BlueprintList, BlueprintSummary
from backend.services import blueprint_service

router = APIRouter(prefix="/blueprints", tags=["blueprints"])

MAX_ID = 2**63 - 1


def summary_fields(blueprint: Blueprint, project: Project) -> dict:
    content = blueprint.generated_content
    report = blueprint.validation_report
    return {
        "id": blueprint.id,
        "project_id": project.id,
        "project_name": project.project_name,
        "original_requirement": project.original_requirement,
        "spec_id": content.get("spec_id", ""),
        "app_name": content.get("intent", {}).get("app_name", ""),
        "consistency_score": report.get("consistency_score", 0),
        "validation_passed": report.get("validation_passed", False),
        "created_at": blueprint.created_at,
    }


def _find(db: Session, auth: AuthContext, blueprint_id: int):
    found = blueprint_service.get_blueprint(db, auth.user.id, blueprint_id)
    if found is None:
        # Same answer for missing and for someone else's record.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Blueprint not found.")
    return found


@router.get("", response_model=BlueprintList)
def list_history(
    search: str = Query(default="", max_length=200, description="Part of a project name"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=MAX_ID),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_session),
):
    rows, total = blueprint_service.list_blueprints(
        db, auth.user.id, search.strip(), limit, offset
    )
    return BlueprintList(
        items=[BlueprintSummary(**summary_fields(b, p)) for b, p in rows], total=total
    )


@router.get("/{blueprint_id}", response_model=BlueprintDetail)
def get_saved_blueprint(
    blueprint_id: int = Path(ge=1, le=MAX_ID),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_session),
):
    blueprint, project = _find(db, auth, blueprint_id)
    return BlueprintDetail(
        **summary_fields(blueprint, project),
        generated_content=blueprint.generated_content,
        validation_report=blueprint.validation_report,
    )


@router.delete("/{blueprint_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_blueprint(
    blueprint_id: int = Path(ge=1, le=MAX_ID),
    auth: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
):
    blueprint, _project = _find(db, auth, blueprint_id)
    blueprint_service.delete_blueprint(db, blueprint)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
