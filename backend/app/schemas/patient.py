
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., ge=0)
    gender: str = Field(..., min_length=1, max_length=20)
    phone: str = Field(..., min_length=5, max_length=30)
    address: str | None = Field(default=None, max_length=250)


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    age: int | None = Field(default=None, ge=0)
    gender: str | None = Field(default=None, min_length=1, max_length=20)
    phone: str | None = Field(default=None, min_length=5, max_length=30)
    address: str | None = Field(default=None, max_length=250)


class PatientResponse(BaseModel):
    id: int
    full_name: str
    age: int
    gender: str
    phone: str
    address: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
