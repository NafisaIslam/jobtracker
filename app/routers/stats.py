from fastapi import APIRouter

from app.crud.stats import get_dashboard_stats
from app.deps import CurrentUser, DbSession
from app.schemas.stats import DashboardStats

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(db: DbSession, current_user: CurrentUser) -> DashboardStats:
    return await get_dashboard_stats(db, owner_id=current_user.id)
