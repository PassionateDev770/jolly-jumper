from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_session
from app.models import Horse, Race, Racecourse, RaceRegistration
from app.race_lifecycle import (
    cancel,
    close_betting,
    ensure_registrations_open,
    finish,
    open_betting,
)
from app.routers.horses import commit_or_409
from app.schemas import (
    ApiResponse,
    RaceCreate,
    RaceDetail,
    RaceRead,
    RaceResult,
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
) -> ApiResponse[RaceDetail]:
    race = get_race_or_404(session, race_id)
    found_race = RaceDetail.model_validate(race)  # participants chargés ici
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


@router.post("/{race_id}/betting-opening")
def open_race_betting(
    race_id: int, session: Session = Depends(get_session)
) -> ApiResponse[RaceDetail]:
    # La route orchestre, le module race_lifecycle décide
    race = get_race_or_404(session, race_id)
    race.status = open_betting(race.status)
    commit_or_409(session)
    session.refresh(race)
    updated_race = RaceDetail.model_validate(race)  # même format que GET
    return ApiResponse(data=updated_race, message=f"Betting opened for race #{race_id}")


@router.post("/{race_id}/betting-closing")
def close_race_betting(
    race_id: int, session: Session = Depends(get_session)
) -> ApiResponse[RaceDetail]:
    race = get_race_or_404(session, race_id)
    race.status = close_betting(race.status)
    commit_or_409(session)
    session.refresh(race)
    updated_race = RaceDetail.model_validate(race)
    return ApiResponse(data=updated_race, message=f"Betting closed for race #{race_id}")


@router.post("/{race_id}/result")
def record_race_result(
    race_id: int, payload: RaceResult, session: Session = Depends(get_session)
) -> ApiResponse[RaceDetail]:
    race = get_race_or_404(session, race_id)
    # Participants lus par la relation race.registrations, sans requête écrite
    participant_ids = [registration.horse_id for registration in race.registrations]
    race.status = finish(race.status, payload.winner_horse_id, participant_ids)
    race.winner_horse_id = payload.winner_horse_id  # seulement si le module accepte
    commit_or_409(session)
    session.refresh(race)
    updated_race = RaceDetail.model_validate(race)
    return ApiResponse(
        data=updated_race, message=f"Result recorded for race #{race_id}"
    )


@router.post("/{race_id}/cancellation")
def cancel_race(
    race_id: int, session: Session = Depends(get_session)
) -> ApiResponse[RaceDetail]:
    race = get_race_or_404(session, race_id)
    race.status = cancel(race.status)
    commit_or_409(session)
    session.refresh(race)
    updated_race = RaceDetail.model_validate(race)
    return ApiResponse(data=updated_race, message=f"Race #{race_id} cancelled")


# HTTP : route POST, code 201 en cas de succès
@router.post("/{race_id}/registrations", status_code=status.HTTP_201_CREATED)
def register_horse(
    # HTTP : race_id est lu dans le chemin ; payload est validé par Pydantic
    # (RegistrationCreate) avant l'appel, une requête invalide donne 422.
    # Règle métier : la cote est > 1, <= 100, avec au plus deux décimales
    # (Field du schéma RegistrationCreate).
    race_id: int,
    payload: RegistrationCreate,
    # Accès aux données : session SQLAlchemy injectée par get_session
    session: Session = Depends(get_session),
) -> ApiResponse[RegistrationRead]:  # HTTP : réponse dans l'enveloppe ApiResponse
    # Orchestration : charger la course (Accès aux données : SELECT par clé
    # primaire ; HTTP : 404 si elle n'existe pas)
    race = get_race_or_404(session, race_id)

    # Règle métier (TD 3) : inscription possible seulement à l'état SCHEDULED.
    # La route ne décide pas : elle consulte le module du cycle de vie, qui lève
    # RaceStateError, traduite en 409 par le gestionnaire d'exceptions de main.py.
    ensure_registrations_open(race.status)

    # Orchestration : vérifier que le cheval existe
    # (Accès aux données : SELECT par clé primaire ; HTTP : 404 sinon)
    if session.get(Horse, payload.horse_id) is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Horse {payload.horse_id} not found"
        )

    # Orchestration : construire et enregistrer l'inscription
    # (Accès aux données : INSERT ajouté à la session, pas encore envoyé)
    registration = RaceRegistration(race_id=race_id, **payload.model_dump())
    session.add(registration)

    # Accès aux données : COMMIT de la transaction.
    # Règle métier « un cheval n'est inscrit qu'une fois à une course » :
    # exprimée UNIQUEMENT par la contrainte UNIQUE (race_id, horse_id) de la base.
    # Un doublon lève IntegrityError, que commit_or_409 annule (rollback) et
    # traduit en HTTP 409 « Data constraint violated ».
    commit_or_409(session)

    # Accès aux données : relire la ligne enregistrée (id attribué par la base)
    session.refresh(registration)

    # HTTP : conversion en schéma de sortie (RegistrationRead, avec horse_name
    # lu via la relation) et réponse dans l'enveloppe
    created_registration = to_registration_read(registration)
    return ApiResponse(
        data=created_registration,
        message=f"Horse #{payload.horse_id} registered in race #{race_id}",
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
