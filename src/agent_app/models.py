import math
from pydantic import BaseModel, Field, model_validator
from typing import Optional


class BudgetInput(BaseModel):
    days: int = Field(..., gt=0, le=365)
    hotel_per_night: float = Field(..., ge=0)
    food_per_day: float = Field(..., ge=0)
    transport: float = Field(..., ge=0)

    @model_validator(mode="after")
    def check_finite(self):
        for field in ("hotel_per_night", "food_per_day", "transport"):
            val = getattr(self, field)
            if not math.isfinite(val):
                raise ValueError(f"Поле '{field}' должно быть конечным числом")
        return self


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
    date: Optional[str] = None


class ExtractedParams(BaseModel):
    city: Optional[str] = None
    days: Optional[int] = None
    hotel_per_night: Optional[float] = None
    food_per_day: Optional[float] = None
    transport: Optional[float] = None
    currency: str = "RUB"

    @model_validator(mode="after")
    def validate_currency(self):
        curr = self.currency
        if curr is not None and not isinstance(curr, str):
            self.currency = "RUB"
        return self