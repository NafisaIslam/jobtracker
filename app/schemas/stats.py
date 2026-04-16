from pydantic import BaseModel

from app.models.application import ApplicationStatus


class DashboardStats(BaseModel):
    total: int
    by_status: dict[ApplicationStatus, int]
    response_rate: float  # share of applications past "applied" status
    interview_rate: float  # share that reached "interview" status or beyond
    avg_days_to_response: float | None  # null if no responses yet
