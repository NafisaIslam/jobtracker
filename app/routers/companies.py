from fastapi import APIRouter, HTTPException, Query, status

from app.crud import company as crud
from app.deps import CurrentUser, DbSession
from app.schemas.company import CompanyCreate, CompanyRead, CompanyUpdate

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=list[CompanyRead])
async def list_companies(
    db: DbSession,
    current_user: CurrentUser,
    search: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[CompanyRead]:
    rows = await crud.list_companies(
        db, owner_id=current_user.id, search=search, limit=limit, offset=offset
    )
    return [CompanyRead.model_validate(c) for c in rows]


@router.post("", response_model=CompanyRead, status_code=status.HTTP_201_CREATED)
async def create_company(
    payload: CompanyCreate, db: DbSession, current_user: CurrentUser
) -> CompanyRead:
    company = await crud.create_company(db, owner_id=current_user.id, data=payload)
    return CompanyRead.model_validate(company)


@router.get("/{company_id}", response_model=CompanyRead)
async def get_company(
    company_id: int, db: DbSession, current_user: CurrentUser
) -> CompanyRead:
    company = await crud.get_company(db, owner_id=current_user.id, company_id=company_id)
    if company is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    return CompanyRead.model_validate(company)


@router.patch("/{company_id}", response_model=CompanyRead)
async def update_company(
    company_id: int, payload: CompanyUpdate, db: DbSession, current_user: CurrentUser
) -> CompanyRead:
    company = await crud.get_company(db, owner_id=current_user.id, company_id=company_id)
    if company is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    updated = await crud.update_company(db, company=company, data=payload)
    return CompanyRead.model_validate(updated)


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_company(company_id: int, db: DbSession, current_user: CurrentUser) -> None:
    company = await crud.get_company(db, owner_id=current_user.id, company_id=company_id)
    if company is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    await crud.delete_company(db, company=company)
