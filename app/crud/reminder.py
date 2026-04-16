from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.reminder import Reminder
from app.schemas.reminder import ReminderCreate


async def list_pending_reminders_for_user(
    db: AsyncSession, *, owner_id: int
) -> list[Reminder]:
    stmt = (
        select(Reminder)
        .join(Application, Application.id == Reminder.application_id)
        .where(Application.owner_id == owner_id, Reminder.completed.is_(False))
        .order_by(Reminder.due_date.asc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_reminder_for_user(
    db: AsyncSession, *, owner_id: int, reminder_id: int
) -> Reminder | None:
    stmt = (
        select(Reminder)
        .join(Application, Application.id == Reminder.application_id)
        .where(Reminder.id == reminder_id, Application.owner_id == owner_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def create_reminder(
    db: AsyncSession, *, application_id: int, data: ReminderCreate
) -> Reminder:
    reminder = Reminder(application_id=application_id, **data.model_dump())
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    return reminder


async def complete_reminder(db: AsyncSession, *, reminder: Reminder) -> Reminder:
    reminder.completed = True
    await db.commit()
    await db.refresh(reminder)
    return reminder


async def delete_reminder(db: AsyncSession, *, reminder: Reminder) -> None:
    await db.delete(reminder)
    await db.commit()
