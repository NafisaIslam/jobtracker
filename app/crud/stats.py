"""Aggregated dashboard stats. One SQL query per metric, no N+1."""

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application, ApplicationStatus
from app.schemas.stats import DashboardStats

# Statuses that indicate the candidate received some response from the company.
RESPONDED = (
    ApplicationStatus.SCREENING,
    ApplicationStatus.INTERVIEW,
    ApplicationStatus.OFFER,
    ApplicationStatus.REJECTED,
)
# Statuses representing reaching the interview stage or beyond.
INTERVIEWED = (ApplicationStatus.INTERVIEW, ApplicationStatus.OFFER)


async def get_dashboard_stats(db: AsyncSession, *, owner_id: int) -> DashboardStats:
    # Two focused queries: one grouped by status for the breakdown, one for
    # scalar aggregates. Cleaner than fighting GROUP BY on the totals.
    by_status_stmt = (
        select(Application.status, func.count(Application.id))
        .where(Application.owner_id == owner_id)
        .group_by(Application.status)
    )
    by_status_result = await db.execute(by_status_stmt)
    by_status: dict[ApplicationStatus, int] = {s: 0 for s in ApplicationStatus}
    for status, count in by_status_result.all():
        by_status[status] = count

    totals_stmt = select(
        func.count(Application.id),
        func.count().filter(Application.status.in_(RESPONDED)),
        func.count().filter(Application.status.in_(INTERVIEWED)),
        func.avg(
            case(
                (
                    Application.status.in_(RESPONDED),
                    func.extract("epoch", Application.updated_at - Application.created_at) / 86400,
                ),
                else_=None,
            )
        ),
    ).where(Application.owner_id == owner_id)
    totals_result = await db.execute(totals_stmt)
    total, responded, interviewed, avg_days = totals_result.one()

    response_rate = (responded / total) if total else 0.0
    interview_rate = (interviewed / total) if total else 0.0

    return DashboardStats(
        total=total,
        by_status=by_status,
        response_rate=round(response_rate, 4),
        interview_rate=round(interview_rate, 4),
        avg_days_to_response=round(float(avg_days), 2) if avg_days is not None else None,
    )
