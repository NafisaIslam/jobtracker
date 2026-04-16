from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.application import ApplicationStatus
from app.schemas.interview import InterviewRead
from app.schemas.reminder import ReminderRead


class ApplicationBase(BaseModel):
    company_id: int
    role_title: str = Field(min_length=1, max_length=255)
    source: str | None = Field(default=None, max_length=100)
    job_url: str | None = Field(default=None, max_length=500)
    applied_date: date
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    notes: str | None = None
    status: ApplicationStatus = ApplicationStatus.APPLIED


class ApplicationCreate(ApplicationBase):
    pass


class ApplicationUpdate(BaseModel):
    company_id: int | None = None
    role_title: str | None = Field(default=None, min_length=1, max_length=255)
    source: str | None = Field(default=None, max_length=100)
    job_url: str | None = Field(default=None, max_length=500)
    applied_date: date | None = None
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    notes: str | None = None
    status: ApplicationStatus | None = None


class ApplicationRead(ApplicationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime


class ApplicationTimeline(ApplicationRead):
    interviews: list[InterviewRead]
    reminders: list[ReminderRead]
