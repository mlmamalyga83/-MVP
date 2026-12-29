from pydantic import BaseModel, Field
from typing import Optional


class BudgetInput(BaseModel):
    days: int = Field(..., gt=0, description="Number of days, must be > 0")
    hotel_per_night: float = Field(..., ge=0, description="Hotel cost per night in RUB")
    food_per_day: float = Field(..., ge=0, description="Food cost per day in RUB")
    transport: float = Field(..., ge=0, description="Transport cost in RUB")


class BudgetOutput(BaseModel):
    total: float
    details: dict


class ExchangeInput(BaseModel):
    from_currency: str = Field(..., min_length=3, max_length=3)
    to_currency: str = Field(..., min_length=3, max_length=3)


class ExchangeOutput(BaseModel):
    rate: float
    from_currency: str
    to_currency: str