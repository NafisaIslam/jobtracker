from fastapi import APIRouter, HTTPException, status

from app.crud import application as application_crud
from app.crud import interview as crud
from app.deps import CurrentUser, DbSession
from app.schemas.interview import InterviewCreate, InterviewRead, InterviewUpdate

# Two routers: nested-create on /applications/{id}/interviews,
# direct read/update/delete on /interviews/{id}.
nested_router = APIRouter(prefix="/applications", tags=["interviews"])
router = APIRouter(prefix="/interviews", tags=["interviews"])


@nested_router.post(
    "/{application_id}/interviews",
    response_model=InterviewRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_interview(
    application_id: int,
    payload: InterviewCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> InterviewRead:
    application = await application_crud.get_application(
        db, owner_id=current_user.id, application_id=application_id
    )
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    interview = await crud.create_interview(db, application_id=application_id, data=payload)
    return InterviewRead.model_validate(interview)


@router.get("/{interview_id}", response_model=InterviewRead)
async def get_interview(
    interview_id: int, db: DbSession, current_user: CurrentUser
) -> InterviewRead:
    interview = await crud.get_interview_for_user(
        db, owner_id=current_user.id, interview_id=interview_id
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    return InterviewRead.model_validate(interview)


@router.patch("/{interview_id}", response_model=InterviewRead)
async def update_interview(
    interview_id: int,
    payload: InterviewUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> InterviewRead:
    interview = await crud.get_interview_for_user(
        db, owner_id=current_user.id, interview_id=interview_id
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    updated = await crud.update_interview(db, interview=interview, data=payload)
    return InterviewRead.model_validate(updated)


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interview(
    interview_id: int, db: DbSession, current_user: CurrentUser
) -> None:
    interview = await crud.get_interview_for_user(
        db, owner_id=current_user.id, interview_id=interview_id
    )
    if interview is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    await crud.delete_interview(db, interview=interview)
