"""Database queries for projects. Every query is limited to one user."""

from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlmodel import Session, col, select

from backend.models.database_models import Blueprint, Project


def create_project(db: Session, user_id: int, name: str, requirement: str) -> Project:
    project = Project(user_id=user_id, project_name=name, original_requirement=requirement)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def get_project(db: Session, user_id: int, project_id: int) -> Optional[Project]:
    return db.exec(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    ).first()


def count_blueprints(db: Session, user_id: int, project_id: int) -> int:
    return db.exec(
        select(func.count(col(Blueprint.id))).where(
            Blueprint.user_id == user_id, Blueprint.project_id == project_id
        )
    ).one()


def list_projects(
    db: Session, user_id: int, search: str, limit: int, offset: int
) -> Tuple[List[Project], int]:
    """Return one page of projects, newest first, and the total match count."""
    filters = [Project.user_id == user_id]
    if search:
        filters.append(col(Project.project_name).contains(search, autoescape=True))
    total = db.exec(select(func.count(col(Project.id))).where(*filters)).one()
    items = db.exec(
        select(Project)
        .where(*filters)
        .order_by(col(Project.created_at).desc(), col(Project.id).desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return list(items), total


def delete_project(db: Session, project: Project) -> None:
    """Delete a project. The database removes its blueprints."""
    db.delete(project)
    db.commit()
