
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class VisitCreate(BaseModel):
    patient_id: int = Field(gt=0)
    doctor_id: int = Field(gt=0)
    reason: str = Field(min_length=3, max_length=500)


class VisitUpdate(BaseModel):
    doctor_id: Optional[int] = Field(default=None, gt=0)
    reason: Optional[str] = Field(default=None, min_length=3, max_length=500)
    status: Optional[str] = None


class VisitResponse(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    reason: str
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
