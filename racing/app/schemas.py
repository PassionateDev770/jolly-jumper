from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field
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


class ApiResponse[T](BaseModel):
    success: bool = True
    data: T | None = None
    message: str | None = None


class ApiError(BaseModel):
    success: bool = False
    error: str
