
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ClinicalNoteCreate(BaseModel):
    note_text: str = Field(min_length=3, max_length=5000)


class ClinicalNoteUpdate(BaseModel):
    note_text: str = Field(min_length=3, max_length=5000)


class ClinicalNoteResponse(BaseModel):
    id: int
    visit_id: int
    doctor_id: int
    note_text: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
