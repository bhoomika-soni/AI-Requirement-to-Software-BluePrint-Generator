"""Saving and reading blueprint history. Every query is limited to one user."""

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from backend.models.database_models import Blueprint, Project, utc_now


class ProjectUnavailable(Exception):
    """The target project does not exist or belongs to someone else."""


def save_blueprint(
    db: Session,
    user_id: int,
    requirement: str,
    result: Dict[str, Any],
    project_id: Optional[int] = None,
    project_name: Optional[str] = None,
) -> Tuple[int, int]:
    """Save a generated blueprint and return ``(project_id, blueprint_id)``.

    Without *project_id* a new project is created. Both rows are committed
    together, so a failure leaves no empty project behind.
    """
    if project_id is None:
        default_name = result.get("intent", {}).get("app_name") or "Untitled project"
        name = ((project_name or "").strip() or default_name)[:200]
        project = Project(user_id=user_id, project_name=name, original_requirement=requirement)
    else:
        project = db.exec(
            select(Project).where(Project.id == project_id, Project.user_id == user_id)
        ).first()
        if project is None:
            raise ProjectUnavailable()
        project.updated_at = utc_now()
    try:
        db.add(project)
        db.flush()
        blueprint = Blueprint(
            project_id=project.id,
            user_id=user_id,
            generated_content=result,
            validation_report=result["validation"],
        )
        db.add(blueprint)
        db.flush()
        ids = (project.id, blueprint.id)
        db.commit()
    except IntegrityError as error:
        # The project was deleted while the blueprint was being generated.
        db.rollback()
        raise ProjectUnavailable() from error
    return ids


def list_blueprints(
    db: Session,
    user_id: int,
    search: str = "",
    limit: int = 20,
    offset: int = 0,
    project_id: Optional[int] = None,
) -> Tuple[List[Tuple[Blueprint, Project]], int]:
    """Return one page of ``(blueprint, project)`` pairs and the total count."""
    on_project = col(Blueprint.project_id) == col(Project.id)
    filters = [Blueprint.user_id == user_id, Project.user_id == user_id]
    if search:
        filters.append(col(Project.project_name).contains(search, autoescape=True))
    if project_id is not None:
        filters.append(Blueprint.project_id == project_id)
    total = db.exec(
        select(func.count(col(Blueprint.id))).join(Project, on_project).where(*filters)
    ).one()
    rows = db.exec(
        select(Blueprint, Project)
        .join(Project, on_project)
        .where(*filters)
        .order_by(col(Blueprint.created_at).desc(), col(Blueprint.id).desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [(blueprint, project) for blueprint, project in rows], total


def get_blueprint(
    db: Session, user_id: int, blueprint_id: int
) -> Optional[Tuple[Blueprint, Project]]:
    blueprint = db.exec(
        select(Blueprint).where(Blueprint.id == blueprint_id, Blueprint.user_id == user_id)
    ).first()
    if blueprint is None:
        return None
    return blueprint, db.get(Project, blueprint.project_id)


def find_content_by_spec_id(db: Session, user_id: int, spec_id: str) -> Optional[Dict[str, Any]]:
    """The saved blueprint JSON with this spec_id, if this user owns it."""
    blueprint = db.exec(
        select(Blueprint).where(
            Blueprint.user_id == user_id,
            col(Blueprint.generated_content)["spec_id"].as_string() == spec_id,
        )
    ).first()
    return blueprint.generated_content if blueprint else None


def delete_blueprint(db: Session, blueprint: Blueprint) -> None:
    """Delete one blueprint. Its project is kept."""
    db.delete(blueprint)
    db.commit()
