from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class LabRequestCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    visit_id: int = Field(gt=0)
    test_name: str = Field(min_length=2, max_length=150)
    instructions: str | None = Field(
        default=None,
        max_length=2000
    )


class LabResultUpdate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    result: str = Field(min_length=1, max_length=5000)


class LabRequestResponse(BaseModel):

    id: int
    visit_id: int
    patient_name: str | None = None
    requested_by: int
    requested_by_name: str | None = None
    test_name: str
    instructions: str | None
    status: Literal["pending", "completed"]
    result: str | None
    completed_by: int | None
    completed_by_name: str | None = None
    visit_reason: str | None = None
    visit_status: str | None = None
    created_at: datetime
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class LabSummaryResponse(BaseModel):

    total_requests: int
    pending_requests: int
    completed_requests: int
    recent_requests: list[LabRequestResponse]