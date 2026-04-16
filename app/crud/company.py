from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.company import Company
from app.schemas.company import CompanyCreate, CompanyUpdate


async def list_companies(
    db: AsyncSession,
    *,
    owner_id: int,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Company]:
    stmt = select(Company).where(Company.owner_id == owner_id)
    if search:
        stmt = stmt.where(Company.name.ilike(f"%{search}%"))
    stmt = stmt.order_by(Company.name).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_company(db: AsyncSession, *, owner_id: int, company_id: int) -> Company | None:
    stmt = select(Company).where(Company.id == company_id, Company.owner_id == owner_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def create_company(db: AsyncSession, *, owner_id: int, data: CompanyCreate) -> Company:
    company = Company(owner_id=owner_id, **data.model_dump())
    db.add(company)
    await db.commit()
    await db.refresh(company)
    return company


async def update_company(db: AsyncSession, *, company: Company, data: CompanyUpdate) -> Company:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(company, field, value)
    await db.commit()
    await db.refresh(company)
    return company


async def delete_company(db: AsyncSession, *, company: Company) -> None:
    await db.delete(company)
    await db.commit()
