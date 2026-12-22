from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BettorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class BettorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    balance: Decimal


class BetCreate(BaseModel):
    bettor_id: int
    race_id: int
    horse_id: int
    stake: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class BetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bettor_id: int
    race_id: int
    horse_id: int
    stake: Decimal
    odds: Decimal
    status: str
    payout: Decimal | None
    placed_at: datetime
    settled_at: datetime | None


class ApiResponse[T](BaseModel):
    success: bool = True
    data: T | None = None
    message: str | None = None


class ApiError(BaseModel):
    success: bool = False
    error: str
