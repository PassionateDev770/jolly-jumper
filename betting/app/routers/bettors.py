from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Bet, Bettor
from app.schemas import ApiResponse, BetRead, BettorCreate, BettorRead

router = APIRouter(prefix="/bettors", tags=["bettors"])


def get_bettor_or_404(session: Session, bettor_id: int) -> Bettor:
    bettor = session.get(Bettor, bettor_id)
    if bettor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Bettor {bettor_id} not found")
    return bettor


@router.get("")
def list_bettors(
    session: Session = Depends(get_session),
) -> ApiResponse[list[BettorRead]]:
    bettors = session.scalars(select(Bettor).order_by(Bettor.id)).all()
    data = [BettorRead.model_validate(bettor) for bettor in bettors]
    return ApiResponse(data=data, message="All bettors retrieved")


@router.get("/{bettor_id}")
def get_bettor(
    bettor_id: int, session: Session = Depends(get_session)
) -> ApiResponse[BettorRead]:
    bettor = BettorRead.model_validate(get_bettor_or_404(session, bettor_id))
    return ApiResponse(data=bettor, message=f"Bettor #{bettor_id} retrieved")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_bettor(
    payload: BettorCreate, session: Session = Depends(get_session)
) -> ApiResponse[BettorRead]:
    bettor = Bettor(**payload.model_dump())  # balance : capital initial du modèle
    session.add(bettor)
    session.commit()
    session.refresh(bettor)
    created_bettor = BettorRead.model_validate(bettor)
    return ApiResponse(data=created_bettor, message=f"Bettor #{bettor.id} created")


@router.get("/{bettor_id}/bets")
def list_bettor_bets(
    bettor_id: int, session: Session = Depends(get_session)
) -> ApiResponse[list[BetRead]]:
    get_bettor_or_404(session, bettor_id)
    query = select(Bet).where(Bet.bettor_id == bettor_id).order_by(Bet.id)
    bets = [BetRead.model_validate(bet) for bet in session.scalars(query).all()]
    return ApiResponse(data=bets, message=f"Bets of bettor #{bettor_id} retrieved")
