from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.bet_rules import INITIAL_BALANCE, BetStatus
from app.database import Base


class Bettor(Base):
    __tablename__ = "bettors"
    __table_args__ = (
        CheckConstraint("balance >= 0", name="bettor_balance_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=INITIAL_BALANCE)


class Bet(Base):
    __tablename__ = "bets"
    __table_args__ = (CheckConstraint("stake > 0", name="bet_stake_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    bettor_id: Mapped[int] = mapped_column(ForeignKey("bettors.id"))
    # Identifiants externes, attribués par Racing Service : pas de clé étrangère
    race_id: Mapped[int]
    horse_id: Mapped[int]
    stake: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    # Cote copiée au moment du pari : le gain reste reproductible
    odds: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    status: Mapped[str] = mapped_column(String(20), default=BetStatus.PLACED)
    payout: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    placed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
