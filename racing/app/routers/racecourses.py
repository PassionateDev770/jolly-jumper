from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Racecourse
from app.schemas import ApiResponse, RacecourseRead

router = APIRouter(prefix="/racecourses", tags=["racecourses"])


@router.get("")
def list_racecourses(
    session: Session = Depends(get_session),
) -> ApiResponse[list[RacecourseRead]]:
    query = select(Racecourse).order_by(Racecourse.id)
    racecourses = [
        RacecourseRead.model_validate(racecourse)
        for racecourse in session.scalars(query).all()
    ]
    return ApiResponse(data=racecourses, message="All racecourses retrieved")


@router.get("/{racecourse_id}")
def get_racecourse(
    racecourse_id: int, session: Session = Depends(get_session)
) -> ApiResponse[RacecourseRead]:
    racecourse = session.get(Racecourse, racecourse_id)
    if racecourse is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Racecourse {racecourse_id} not found"
        )
    found_racecourse = RacecourseRead.model_validate(racecourse)
    return ApiResponse(
        data=found_racecourse, message=f"Racecourse #{racecourse_id} retrieved"
    )
