"""Request and response models for projects and blueprint history."""

from datetime import datetime, timezone
from typing import Annotated, Any, Dict, List

from pydantic import AfterValidator, BaseModel, Field, field_validator


def _as_utc(value: datetime) -> datetime:
    """SQLite returns naive values that are UTC. Label them for the client."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


class ProjectCreateRequest(BaseModel):
    project_name: str = Field(max_length=200)
    original_requirement: str = Field(max_length=20000)

    @field_validator("project_name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Project name cannot be blank.")
        return value

    @field_validator("original_requirement")
    @classmethod
    def _require_text(cls, value: str) -> str:
        # Stored exactly as written.
        if not value.strip():
            raise ValueError("Requirement cannot be blank.")
        return value


class ProjectOut(BaseModel):
    id: int
    project_name: str
    original_requirement: str
    created_at: UtcDatetime
    updated_at: UtcDatetime
    blueprint_count: int


class ProjectList(BaseModel):
    items: List[ProjectOut]
    total: int


class BlueprintSummary(BaseModel):
    id: int
    project_id: int
    project_name: str
    original_requirement: str
    spec_id: str
    app_name: str
    consistency_score: float
    validation_passed: bool
    created_at: UtcDatetime


class BlueprintList(BaseModel):
    items: List[BlueprintSummary]
    total: int


class BlueprintDetail(BlueprintSummary):
    generated_content: Dict[str, Any]
    validation_report: Dict[str, Any]


class ProjectDetail(ProjectOut):
    blueprints: List[BlueprintSummary]
