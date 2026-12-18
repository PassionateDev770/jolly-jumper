from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_session
from app.models import Horse, Race, Racecourse, RaceRegistration
from app.routers.horses import commit_or_409
from app.schemas import (
    ApiResponse,
    RaceCreate,
    RaceRead,
    RegistrationCreate,
    RegistrationRead,
)

router = APIRouter(prefix="/races", tags=["races"])


def get_race_or_404(session: Session, race_id: int) -> Race:
    race = session.get(Race, race_id)
    if race is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Race {race_id} not found")
    return race


def ensure_racecourse_exists(session: Session, racecourse_id: int) -> None:
    if session.get(Racecourse, racecourse_id) is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Racecourse {racecourse_id} not found"
        )


def to_registration_read(registration: RaceRegistration) -> RegistrationRead:
    # horse_name n'est pas une colonne : on le lit à travers la relation
    return RegistrationRead(
        id=registration.id,
        race_id=registration.race_id,
        horse_id=registration.horse_id,
        horse_name=registration.horse.name,
        odds=registration.odds,
    )


@router.get("")
def list_races(
    session: Session = Depends(get_session),
) -> ApiResponse[list[RaceRead]]:
    query = select(Race).order_by(Race.scheduled_at, Race.id)
    races = [RaceRead.model_validate(race) for race in session.scalars(query).all()]
    return ApiResponse(data=races, message="All races retrieved")


@router.get("/{race_id}")
def get_race(
    race_id: int, session: Session = Depends(get_session)
) -> ApiResponse[RaceRead]:
    race = get_race_or_404(session, race_id)
    found_race = RaceRead.model_validate(race)
    return ApiResponse(data=found_race, message=f"Race #{race_id} retrieved")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_race(
    payload: RaceCreate, session: Session = Depends(get_session)
) -> ApiResponse[RaceRead]:
    # 404 explicite plutôt que le 409 que donnerait la clé étrangère
    ensure_racecourse_exists(session, payload.racecourse_id)
    race = Race(**payload.model_dump())  # status : valeur par défaut du modèle
    session.add(race)
    commit_or_409(session)
    session.refresh(race)
    created_race = RaceRead.model_validate(race)
    return ApiResponse(data=created_race, message=f"Race #{created_race.id} created")


@router.post("/{race_id}/registrations", status_code=status.HTTP_201_CREATED)
def register_horse(
    race_id: int,
    payload: RegistrationCreate,
    session: Session = Depends(get_session),
) -> ApiResponse[RegistrationRead]:
    get_race_or_404(session, race_id)
    if session.get(Horse, payload.horse_id) is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Horse {payload.horse_id} not found"
        )
    registration = RaceRegistration(race_id=race_id, **payload.model_dump())
    session.add(registration)
    commit_or_409(session)  # contrainte d'unicité (race_id, horse_id) -> 409
    session.refresh(registration)
    created_registration = to_registration_read(registration)
    return ApiResponse(
        data=created_registration,
        message=f"Horse #{payload.horse_id} registered for race #{race_id}",
    )


@router.get("/{race_id}/registrations")
def list_registrations(
    race_id: int, session: Session = Depends(get_session)
) -> ApiResponse[list[RegistrationRead]]:
    get_race_or_404(session, race_id)
    query = (
        select(RaceRegistration)
        .options(selectinload(RaceRegistration.horse))  # tous les chevaux en 1 requête
        .where(RaceRegistration.race_id == race_id)
        .order_by(RaceRegistration.id)
    )
    registrations = [
        to_registration_read(registration)
        for registration in session.scalars(query).all()
    ]
    return ApiResponse(
        data=registrations, message=f"Registrations of race #{race_id} retrieved"
    )
