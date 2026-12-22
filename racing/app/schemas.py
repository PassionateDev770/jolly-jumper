from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from typing_extensions import TypedDict


class HorseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(gt=0)


class HorseUpdate(TypedDict, total=False):
    """Pour PATCH : chaque champ peut être omis."""

    name: Annotated[str, Field(min_length=1, max_length=100)]
    age: Annotated[int, Field(gt=0)]


class HorseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    age: int


class RacecourseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    city: str


class RaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    racecourse_id: int
    scheduled_at: AwareDatetime


class RaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    racecourse_id: int
    scheduled_at: AwareDatetime
    status: str
    winner_horse_id: int | None


class RaceParticipant(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    horse_id: int
    odds: Decimal


class RaceDetail(BaseModel):
    """Lecture d'une course : RaceRead plus ses participants et leurs cotes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    racecourse_id: int
    scheduled_at: AwareDatetime
    status: str
    registrations: list[RaceParticipant]
    winner_horse_id: int | None


class RaceResult(BaseModel):
    winner_horse_id: int


class RegistrationCreate(BaseModel):
    horse_id: int
    odds: Decimal = Field(gt=1, le=100, max_digits=5, decimal_places=2)


class RegistrationRead(BaseModel):
    id: int
    race_id: int
    horse_id: int
    horse_name: str
    odds: Decimal


class ApiResponse[T](BaseModel):
    success: bool = True
    data: T | None = None
    message: str | None = None


class ApiError(BaseModel):
    success: bool = False
    error: str
