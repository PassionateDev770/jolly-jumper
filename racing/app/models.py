from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.race_lifecycle import RaceStatus


class Horse(Base):
    __tablename__ = "horses"
    __table_args__ = (CheckConstraint("age > 0", name="horse_age_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    age: Mapped[int]


class Racecourse(Base):
    __tablename__ = "racecourses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100))


class Race(Base):
    __tablename__ = "races"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    racecourse_id: Mapped[int] = mapped_column(ForeignKey("racecourses.id"))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default=RaceStatus.SCHEDULED)
    # Gagnant : vide tant que la course n'est pas terminée
    winner_horse_id: Mapped[int | None] = mapped_column(ForeignKey("horses.id"))
    # Participants de la course, chargés par SQLAlchemy à partir de race_id
    registrations: Mapped[list["RaceRegistration"]] = relationship(
        order_by="RaceRegistration.id"
    )


class RaceRegistration(Base):
    __tablename__ = "race_registrations"
    __table_args__ = (
        UniqueConstraint("race_id", "horse_id", name="registration_race_horse_unique"),
        CheckConstraint("odds > 1 AND odds <= 100", name="registration_odds_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    race_id: Mapped[int] = mapped_column(ForeignKey("races.id"))
    horse_id: Mapped[int] = mapped_column(ForeignKey("horses.id"))
    odds: Mapped[Decimal] = mapped_column(Numeric(5, 2))

    # Cheval inscrit, chargé par SQLAlchemy à partir de horse_id
    horse: Mapped[Horse] = relationship()
