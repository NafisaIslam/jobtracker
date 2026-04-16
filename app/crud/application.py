from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.application import Application, ApplicationStatus
from app.schemas.application import ApplicationCreate, ApplicationUpdate


async def list_applications(
    db: AsyncSession,
    *,
    owner_id: int,
    status: ApplicationStatus | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Application]:
    stmt = select(Application).where(Application.owner_id == owner_id)
    if status is not None:
        stmt = stmt.where(Application.status == status)
    stmt = stmt.order_by(Application.applied_date.desc()).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_application(
    db: AsyncSession, *, owner_id: int, application_id: int
) -> Application | None:
    stmt = select(Application).where(
        Application.id == application_id, Application.owner_id == owner_id
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_application_with_relations(
    db: AsyncSession, *, owner_id: int, application_id: int
) -> Application | None:
    stmt = (
        select(Application)
        .where(Application.id == application_id, Application.owner_id == owner_id)
        .options(selectinload(Application.interviews), selectinload(Application.reminders))
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def create_application(
    db: AsyncSession, *, owner_id: int, data: ApplicationCreate
) -> Application:
    application = Application(owner_id=owner_id, **data.model_dump())
    db.add(application)
    await db.commit()
    await db.refresh(application)
    return application


async def update_application(
    db: AsyncSession, *, application: Application, data: ApplicationUpdate
) -> Application:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(application, field, value)
    await db.commit()
    await db.refresh(application)
    return application


async def delete_application(db: AsyncSession, *, application: Application) -> None:
    await db.delete(application)
    await db.commit()
