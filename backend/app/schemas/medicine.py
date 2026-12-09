
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class MedicineCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    name: str = Field(min_length=2, max_length=150)

    stock_quantity: int = Field(ge=0)


class MedicineStockUpdate(BaseModel):

    quantity_to_add: int = Field(gt=0)


class MedicineResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    name: str

    stock_quantity: int

    active: bool

    created_at: datetime
