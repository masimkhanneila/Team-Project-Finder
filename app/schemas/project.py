from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

CATEGORIES = ("Technology", "Research", "Design", "Business", "Social Impact", "Other")


class ProjectCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=15, max_length=3000)
    skills_required: str = Field(min_length=2, max_length=250)
    category: str = Field(default="Technology")
    team_size: int = Field(ge=2, le=12)
    is_open: bool = True
    roles: str = Field(default="", max_length=500)

    @field_validator("title", "description", "skills_required")
    @classmethod
    def nonblank(cls, value: str, info: ValidationInfo) -> str:
        value = value.strip()
        minimum = {"title": 3, "description": 15, "skills_required": 2}[info.field_name]
        if len(value) < minimum:
            raise ValueError(f"{info.field_name} must contain at least {minimum} non-space characters")
        if info.field_name == "skills_required" and not value.replace(",", "").strip():
            raise ValueError("List at least one skill")
        return value

    @field_validator("category")
    @classmethod
    def valid_category(cls, value: str) -> str:
        if value not in CATEGORIES:
            raise ValueError("Choose a listed category")
        return value


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, min_length=15, max_length=3000)
    skills_required: str | None = Field(default=None, min_length=2, max_length=250)
    category: str | None = None
    team_size: int | None = Field(default=None, ge=2, le=12)
    is_open: bool | None = None
    roles: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def reject_nulls(self):
        for name in self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self

    @field_validator("title", "description", "skills_required")
    @classmethod
    def nonblank(cls, value: str | None, info: ValidationInfo) -> str | None:
        if value is None:
            return None
        value = value.strip()
        minimum = {"title": 3, "description": 15, "skills_required": 2}[info.field_name]
        if len(value) < minimum:
            raise ValueError(f"{info.field_name} must contain at least {minimum} non-space characters")
        if info.field_name == "skills_required" and not value.replace(",", "").strip():
            raise ValueError("List at least one skill")
        return value

    @field_validator("category")
    @classmethod
    def valid_category(cls, value: str | None) -> str | None:
        if value is not None and value not in CATEGORIES:
            raise ValueError("Choose a listed category")
        return value


class TeamMemberOut(BaseModel):
    id: int
    full_name: str
    is_creator: bool
    role: str = ""


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_id: int
    owner_name: str
    title: str
    description: str
    skills_required: str
    category: str
    team_size: int
    is_open: bool
    roles: str
    open_roles: list[str]
    members_count: int
    spots_left: int
    created_at: datetime
    updated_at: datetime


class ProjectDetailOut(ProjectOut):
    members: list[TeamMemberOut]
