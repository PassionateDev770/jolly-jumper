from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import racing_client
from app.bet_rules import ensure_bet_allowed
from app.database import get_session
from app.models import Bet
from app.routers.bettors import get_bettor_or_404
from app.schemas import ApiResponse, BetCreate, BetRead

router = APIRouter(prefix="/bets", tags=["bets"])


def commit_or_409(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Data constraint violated")


@router.get("/{bet_id}")
def get_bet(
    bet_id: int, session: Session = Depends(get_session)
) -> ApiResponse[BetRead]:
    bet = session.get(Bet, bet_id)
    if bet is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Bet {bet_id} not found")
    return ApiResponse(
        data=BetRead.model_validate(bet), message=f"Bet #{bet_id} retrieved"
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def place_bet(
    payload: BetCreate, session: Session = Depends(get_session)
) -> ApiResponse[BetRead]:
    # La route orchestre, le module bet_rules décide
    bettor = get_bettor_or_404(session, payload.bettor_id)
    race = racing_client.get_race_or_404(payload.race_id)
    odds_by_horse = racing_client.get_odds_by_horse(race)

    # Verrouille la ligne du parieur et relit son solde : deux paris simultanés
    # ne peuvent pas dépenser le même solde
    session.refresh(bettor, with_for_update=True)
    ensure_bet_allowed(
        race["status"], payload.horse_id, odds_by_horse, payload.stake, bettor.balance
    )

    # Débit et pari dans la même transaction : l'un ne va jamais sans l'autre
    bettor.balance -= payload.stake
    bet = Bet(**payload.model_dump(), odds=odds_by_horse[payload.horse_id])
    session.add(bet)
    commit_or_409(session)
    session.refresh(bet)
    return ApiResponse(
        data=BetRead.model_validate(bet), message=f"Bet #{bet.id} placed"
    )
