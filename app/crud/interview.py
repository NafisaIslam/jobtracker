from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.interview import Interview
from app.schemas.interview import InterviewCreate, InterviewUpdate


async def get_interview_for_user(
    db: AsyncSession, *, owner_id: int, interview_id: int
) -> Interview | None:
    """Load interview only if its parent application belongs to owner."""
    stmt = (
        select(Interview)
        .join(Application, Application.id == Interview.application_id)
        .where(Interview.id == interview_id, Application.owner_id == owner_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def create_interview(
    db: AsyncSession, *, application_id: int, data: InterviewCreate
) -> Interview:
    interview = Interview(application_id=application_id, **data.model_dump())
    db.add(interview)
    await db.commit()
    await db.refresh(interview)
    return interview


async def update_interview(
    db: AsyncSession, *, interview: Interview, data: InterviewUpdate
) -> Interview:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(interview, field, value)
    await db.commit()
    await db.refresh(interview)
    return interview


async def delete_interview(db: AsyncSession, *, interview: Interview) -> None:
    await db.delete(interview)
    await db.commit()
