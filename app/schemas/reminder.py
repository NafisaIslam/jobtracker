from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReminderBase(BaseModel):
    due_date: datetime
    message: str = Field(min_length=1, max_length=500)


class ReminderCreate(ReminderBase):
    pass


class ReminderRead(ReminderBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    completed: bool
    created_at: datetime
    updated_at: datetime
