"""Project management routes."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlmodel import Session

from backend.database import get_session
from backend.dependencies import AuthContext, get_current_auth, require_csrf
from backend.models.database_models import Project
from backend.models.project_schemas import (
    BlueprintSummary,
    ProjectCreateRequest,
    ProjectDetail,
    ProjectList,
    ProjectOut,
)
from backend.routes.blueprints import MAX_ID, summary_fields
from backend.services import blueprint_service, project_service

router = APIRouter(prefix="/projects", tags=["projects"])


def _fields(db: Session, project: Project) -> dict:
    return {
        "id": project.id,
        "project_name": project.project_name,
        "original_requirement": project.original_requirement,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "blueprint_count": project_service.count_blueprints(db, project.user_id, project.id),
    }


def _find(db: Session, auth: AuthContext, project_id: int) -> Project:
    project = project_service.get_project(db, auth.user.id, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found.")
    return project


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    body: ProjectCreateRequest,
    auth: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
):
    project = project_service.create_project(
        db, auth.user.id, body.project_name, body.original_requirement
    )
    return ProjectOut(**_fields(db, project))


@router.get("", response_model=ProjectList)
def list_projects(
    search: str = Query(default="", max_length=200, description="Part of a project name"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=MAX_ID),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_session),
):
    projects, total = project_service.list_projects(
        db, auth.user.id, search.strip(), limit, offset
    )
    return ProjectList(items=[ProjectOut(**_fields(db, p)) for p in projects], total=total)


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(
    project_id: int = Path(ge=1, le=MAX_ID),
    auth: AuthContext = Depends(get_current_auth),
    db: Session = Depends(get_session),
):
    project = _find(db, auth, project_id)
    # The 100 newest; /blueprints pages through the full history.
    rows, _total = blueprint_service.list_blueprints(
        db, auth.user.id, limit=100, project_id=project_id
    )
    return ProjectDetail(
        **_fields(db, project),
        blueprints=[BlueprintSummary(**summary_fields(b, p)) for b, p in rows],
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int = Path(ge=1, le=MAX_ID),
    auth: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
):
    project_service.delete_project(db, _find(db, auth, project_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
