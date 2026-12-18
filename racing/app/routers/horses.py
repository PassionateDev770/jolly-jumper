from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Horse, RaceRegistration
from app.schemas import ApiResponse, HorseCreate, HorseRead, HorseUpdate

router = APIRouter(prefix="/horses", tags=["horses"])


def get_or_404(session: Session, horse_id: int) -> Horse:
    horse = session.get(Horse, horse_id)
    if horse is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Horse {horse_id} not found")
    return horse


def commit_or_409(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Data constraint violated")


@router.get("")
def list_horses(
    session: Session = Depends(get_session),
) -> ApiResponse[list[HorseRead]]:
    query = select(Horse).order_by(Horse.id)
    horses = [HorseRead.model_validate(h) for h in session.scalars(query).all()]
    return ApiResponse(data=horses, message="All horses retrieved")


@router.get("/{horse_id}")
def get_horse(
    horse_id: int, session: Session = Depends(get_session)
) -> ApiResponse[HorseRead]:
    horse = get_or_404(session, horse_id)
    found_horse = HorseRead.model_validate(horse)
    return ApiResponse(data=found_horse, message=f"Horse #{horse_id} retrieved")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_horse(
    payload: HorseCreate, session: Session = Depends(get_session)
) -> ApiResponse[HorseRead]:
    horse = Horse(**payload.model_dump())
    session.add(horse)
    commit_or_409(session)
    session.refresh(horse)
    created_horse = HorseRead.model_validate(horse)
    return ApiResponse(data=created_horse, message=f"Horse #{created_horse.id} created")


@router.patch("/{horse_id}")
def update_horse(
    horse_id: int,
    payload: HorseUpdate,
    session: Session = Depends(get_session),
) -> ApiResponse[HorseRead]:
    horse = get_or_404(session, horse_id)
    for field, value in payload.items():
        setattr(horse, field, value)
    commit_or_409(session)
    session.refresh(horse)
    updated_horse = HorseRead.model_validate(horse)
    return ApiResponse(data=updated_horse, message=f"Horse #{horse_id} updated")


@router.put("/{horse_id}")
def replace_horse(
    horse_id: int,
    payload: HorseCreate,
    session: Session = Depends(get_session),
) -> ApiResponse[HorseRead]:
    horse = get_or_404(session, horse_id)
    for field, value in payload.model_dump().items():
        setattr(horse, field, value)
    commit_or_409(session)
    session.refresh(horse)
    replaced_horse = HorseRead.model_validate(horse)
    return ApiResponse(data=replaced_horse, message=f"Horse #{horse_id} replaced")


@router.delete("/{horse_id}", status_code=status.HTTP_200_OK)
def delete_horse(
    horse_id: int, session: Session = Depends(get_session)
) -> ApiResponse[None]:
    horse = get_or_404(session, horse_id)
    registered = session.scalars(
        select(RaceRegistration.id).where(RaceRegistration.horse_id == horse_id)
    ).first()
    if registered is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Horse {horse_id} is registered in at least one race",
        )
    session.delete(horse)
    commit_or_409(session)
    return ApiResponse(message=f"Horse #{horse_id} deleted")
