from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.interview import InterviewFormat, InterviewOutcome


class InterviewBase(BaseModel):
    round_number: int = Field(default=1, ge=1)
    scheduled_at: datetime
    format: InterviewFormat
    interviewer_name: str | None = Field(default=None, max_length=255)
    notes: str | None = None
    outcome: InterviewOutcome = InterviewOutcome.PENDING


class InterviewCreate(InterviewBase):
    pass


class InterviewUpdate(BaseModel):
    round_number: int | None = Field(default=None, ge=1)
    scheduled_at: datetime | None = None
    format: InterviewFormat | None = None
    interviewer_name: str | None = Field(default=None, max_length=255)
    notes: str | None = None
    outcome: InterviewOutcome | None = None


class InterviewRead(InterviewBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    created_at: datetime
    updated_at: datetime
