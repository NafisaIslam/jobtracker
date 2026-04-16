"""SQLAlchemy ORM models.

Importing this package guarantees every model is registered on
`Base.metadata`, which Alembic autogenerate relies on.
"""

from app.models.application import Application, ApplicationStatus
from app.models.base import Base
from app.models.company import Company
from app.models.interview import Interview, InterviewFormat, InterviewOutcome
from app.models.reminder import Reminder
from app.models.user import User

__all__ = [
    "Application",
    "ApplicationStatus",
    "Base",
    "Company",
    "Interview",
    "InterviewFormat",
    "InterviewOutcome",
    "Reminder",
    "User",
]
