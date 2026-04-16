from fastapi import APIRouter, HTTPException, status

from app.crud import application as application_crud
from app.crud import reminder as crud
from app.deps import CurrentUser, DbSession
from app.schemas.reminder import ReminderCreate, ReminderRead

nested_router = APIRouter(prefix="/applications", tags=["reminders"])
router = APIRouter(prefix="/reminders", tags=["reminders"])


@nested_router.post(
    "/{application_id}/reminders",
    response_model=ReminderRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_reminder(
    application_id: int,
    payload: ReminderCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> ReminderRead:
    application = await application_crud.get_application(
        db, owner_id=current_user.id, application_id=application_id
    )
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    reminder = await crud.create_reminder(db, application_id=application_id, data=payload)
    return ReminderRead.model_validate(reminder)


@router.get("", response_model=list[ReminderRead])
async def list_pending(db: DbSession, current_user: CurrentUser) -> list[ReminderRead]:
    rows = await crud.list_pending_reminders_for_user(db, owner_id=current_user.id)
    return [ReminderRead.model_validate(r) for r in rows]


@router.patch("/{reminder_id}/complete", response_model=ReminderRead)
async def complete(
    reminder_id: int, db: DbSession, current_user: CurrentUser
) -> ReminderRead:
    reminder = await crud.get_reminder_for_user(
        db, owner_id=current_user.id, reminder_id=reminder_id
    )
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    updated = await crud.complete_reminder(db, reminder=reminder)
    return ReminderRead.model_validate(updated)


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder(
    reminder_id: int, db: DbSession, current_user: CurrentUser
) -> None:
    reminder = await crud.get_reminder_for_user(
        db, owner_id=current_user.id, reminder_id=reminder_id
    )
    if reminder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    await crud.delete_reminder(db, reminder=reminder)
