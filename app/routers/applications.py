from fastapi import APIRouter, HTTPException, Query, status

from app.crud import application as crud
from app.crud import company as company_crud
from app.deps import CurrentUser, DbSession
from app.models.application import ApplicationStatus
from app.schemas.application import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationTimeline,
    ApplicationUpdate,
)

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationRead])
async def list_applications(
    db: DbSession,
    current_user: CurrentUser,
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[ApplicationRead]:
    rows = await crud.list_applications(
        db,
        owner_id=current_user.id,
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    return [ApplicationRead.model_validate(a) for a in rows]


@router.post("", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
async def create_application(
    payload: ApplicationCreate, db: DbSession, current_user: CurrentUser
) -> ApplicationRead:
    company = await company_crud.get_company(
        db, owner_id=current_user.id, company_id=payload.company_id
    )
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="company_id does not exist or is not yours",
        )
    application = await crud.create_application(db, owner_id=current_user.id, data=payload)
    return ApplicationRead.model_validate(application)


@router.get("/{application_id}", response_model=ApplicationRead)
async def get_application(
    application_id: int, db: DbSession, current_user: CurrentUser
) -> ApplicationRead:
    application = await crud.get_application(
        db, owner_id=current_user.id, application_id=application_id
    )
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    return ApplicationRead.model_validate(application)


@router.patch("/{application_id}", response_model=ApplicationRead)
async def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApplicationRead:
    application = await crud.get_application(
        db, owner_id=current_user.id, application_id=application_id
    )
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    if payload.company_id is not None:
        company = await company_crud.get_company(
            db, owner_id=current_user.id, company_id=payload.company_id
        )
        if company is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="company_id does not exist or is not yours",
            )
    updated = await crud.update_application(db, application=application, data=payload)
    return ApplicationRead.model_validate(updated)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(
    application_id: int, db: DbSession, current_user: CurrentUser
) -> None:
    application = await crud.get_application(
        db, owner_id=current_user.id, application_id=application_id
    )
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    await crud.delete_application(db, application=application)


@router.get("/{application_id}/timeline", response_model=ApplicationTimeline)
async def get_timeline(
    application_id: int, db: DbSession, current_user: CurrentUser
) -> ApplicationTimeline:
    application = await crud.get_application_with_relations(
        db, owner_id=current_user.id, application_id=application_id
    )
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    return ApplicationTimeline.model_validate(application)
