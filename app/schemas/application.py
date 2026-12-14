from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ApplyIn(BaseModel):
    message: str = Field(default="", max_length=500)
    role: str = Field(default="", max_length=80)


class DecisionIn(BaseModel):
    status: Literal["accepted", "rejected"]


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    project_title: str
    applicant_id: int
    applicant_name: str
    message: str
    status: str
    created_at: datetime
    role: str
    invited: bool
