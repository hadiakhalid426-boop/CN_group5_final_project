
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class PrescriptionCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    visit_id: int = Field(gt=0)

    medicine_id: int = Field(gt=0)

    dosage: str = Field(
        min_length=1,
        max_length=150
    )

    instructions: str | None = Field(
        default=None,
        max_length=2000
    )

    quantity: int = Field(gt=0)


class PrescriptionResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    visit_id: int

    doctor_id: int

    medicine_id: int

    dosage: str

    instructions: str | None

    quantity: int

    status: Literal["pending", "dispensed"]

    created_at: datetime


class DispenseResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    prescription_id: int

    dispensed_by: int

    quantity: int

    dispensed_at: datetime
