from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, engine
from app.race_lifecycle import RaceStateError
from app.routers import horses, racecourses, races
from app.schemas import ApiError, ApiResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Racing Service", lifespan=lifespan)
app.include_router(horses.router)
app.include_router(racecourses.router)
app.include_router(races.router)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    body = ApiError(error=str(exc.detail))
    return JSONResponse(status_code=exc.status_code, content=body.model_dump())


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    messages = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
    body = ApiError(error="; ".join(messages))
    return JSONResponse(status_code=422, content=body.model_dump())


@app.exception_handler(RaceStateError)
async def race_state_exception_handler(
    request: Request, exc: RaceStateError
) -> JSONResponse:
    # Règle métier violée : 409 Conflict dans l'enveloppe ApiError
    body = ApiError(error=str(exc))
    return JSONResponse(status_code=409, content=body.model_dump())


@app.get("/")
def home() -> ApiResponse[None]:
    return ApiResponse(message="Welcome to Racing Service API")


@app.get("/health")
def health() -> ApiResponse[None]:
    return ApiResponse(message="Racing Service API is healthy")
