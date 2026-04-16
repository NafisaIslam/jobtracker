"""Seed the DB with realistic demo data for local exploration.

Run (from the project root):

    uv run python -m scripts.seed

Creates:
- demo user:    demo@example.com / password123
- 4 companies   (Berlin, Munich, Leipzig, Chemnitz)
- 12 applications with varied statuses (applied / screening / interview / offer / rejected)
- 3 interviews  on the active applications
- 3 reminders   (2 pending + 1 completed)

Idempotent: safe to run multiple times — wipes + reseeds demo@example.com's data
(but leaves any other users untouched).
"""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, select

from app.crud.user import create_user, get_user_by_email
from app.database import AsyncSessionLocal
from app.models import (
    Application,
    ApplicationStatus,
    Company,
    Interview,
    InterviewFormat,
    InterviewOutcome,
    Reminder,
    User,
)

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "password123"

NOW = datetime.now(UTC)
TODAY = date.today()


async def _wipe_demo_user(db, user: User) -> None:
    """Remove prior seed data for this user (but not the user itself)."""
    await db.execute(delete(Application).where(Application.owner_id == user.id))
    await db.execute(delete(Company).where(Company.owner_id == user.id))
    await db.commit()


async def _get_or_create_demo_user(db) -> User:
    user = await get_user_by_email(db, DEMO_EMAIL)
    if user is not None:
        return user
    return await create_user(db, email=DEMO_EMAIL, password=DEMO_PASSWORD, full_name="Demo User")


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        user = await _get_or_create_demo_user(db)
        await _wipe_demo_user(db, user)

        companies_data = [
            ("Acme GmbH", "https://acme.example", "Berlin", "Met at JobFair 2026"),
            ("Beta Robotics", "https://beta-robotics.example", "Munich", "YC-backed, Python shop"),
            ("Gamma Analytics", "https://gamma.example", "Leipzig", "Data platform team"),
            ("Delta Systems", "https://delta.example", "Chemnitz", "Local Mittelstand, Django"),
        ]
        companies = []
        for name, website, location, notes in companies_data:
            c = Company(
                owner_id=user.id, name=name, website=website, location=location, notes=notes
            )
            db.add(c)
            companies.append(c)
        await db.commit()
        for c in companies:
            await db.refresh(c)
        acme, beta, gamma, delta = companies

        applications_data = [
            # (company, title, source, status, days_ago, salary_min, salary_max)
            (acme, "Junior Python Backend Developer", "LinkedIn", "applied", 2, 48000, 55000),
            (acme, "Python Automation Engineer", "StepStone", "applied", 5, 45000, 52000),
            (beta, "Junior Backend (Python/FastAPI)", "Xing", "screening", 10, 50000, 58000),
            (beta, "Python Developer (Remote)", "LinkedIn", "applied", 4, 52000, 60000),
            (gamma, "Data Platform Engineer", "Referral", "interview", 14, 55000, 65000),
            (gamma, "Python Junior — Analytics", "LinkedIn", "screening", 8, 47000, 54000),
            (delta, "Django Developer (Junior)", "Company site", "offer", 21, 48000, 54000),
            (delta, "Full-Stack Junior (Django + React)", "get-in-IT", "applied", 3, 46000, 52000),
            (acme, "Backend Intern", "StepStone", "rejected", 28, 36000, 40000),
            (beta, "Python Backend Engineer", "LinkedIn", "applied", 1, 55000, 62000),
            (gamma, "ETL Developer", "StepStone", "screening", 12, 49000, 57000),
            (delta, "Junior API Developer", "Xing", "applied", 6, 46000, 53000),
        ]

        applications = []
        for company, title, source, status_str, days_ago, smin, smax in applications_data:
            applied_date = TODAY - timedelta(days=days_ago)
            app_obj = Application(
                owner_id=user.id,
                company_id=company.id,
                role_title=title,
                source=source,
                job_url=f"{company.website}/jobs/{title.lower().replace(' ', '-').replace('(', '').replace(')', '').replace('/', '-')}",
                status=ApplicationStatus(status_str),
                applied_date=applied_date,
                salary_min=smin,
                salary_max=smax,
                notes=f"Applied via {source}",
            )
            db.add(app_obj)
            applications.append(app_obj)
        await db.commit()
        for a in applications:
            await db.refresh(a)

        interview_app = next(a for a in applications if a.status == ApplicationStatus.INTERVIEW)
        offer_app = next(a for a in applications if a.status == ApplicationStatus.OFFER)

        interviews_data = [
            (
                interview_app.id,
                1,
                NOW - timedelta(days=7),
                InterviewFormat.PHONE,
                "Sarah Müller",
                "HR screening. Culture fit + German level. Went well.",
                InterviewOutcome.PASSED,
            ),
            (
                interview_app.id,
                2,
                NOW + timedelta(days=3),
                InterviewFormat.TECHNICAL,
                "Jan Becker",
                "Live coding: FastAPI task. Prepare REST design + async questions.",
                InterviewOutcome.PENDING,
            ),
            (
                offer_app.id,
                1,
                NOW - timedelta(days=14),
                InterviewFormat.ONSITE,
                "Markus Weber",
                "Team meet + architecture chat. Went on-site in Chemnitz.",
                InterviewOutcome.PASSED,
            ),
        ]
        for app_id, rnd, when, fmt, who, notes, outcome in interviews_data:
            db.add(
                Interview(
                    application_id=app_id,
                    round_number=rnd,
                    scheduled_at=when,
                    format=fmt,
                    interviewer_name=who,
                    notes=notes,
                    outcome=outcome,
                )
            )

        reminders_data = [
            (interview_app.id, NOW + timedelta(days=2), "Prep: review FastAPI async + SQLAlchemy", False),
            (offer_app.id, NOW + timedelta(days=1), "Reply to Delta with decision", False),
            (
                applications[2].id,
                NOW - timedelta(days=5),
                "Follow up on Beta Robotics screening",
                True,
            ),
        ]
        for app_id, due, msg, completed in reminders_data:
            db.add(
                Reminder(application_id=app_id, due_date=due, message=msg, completed=completed)
            )

        await db.commit()

        # Final counts for the stdout summary
        user_apps = await db.execute(
            select(Application).where(Application.owner_id == user.id)
        )
        print(
            f"\n✓ Seeded {DEMO_EMAIL}\n"
            f"  - {len(companies)} companies\n"
            f"  - {len(user_apps.scalars().all())} applications\n"
            f"  - {len(interviews_data)} interviews\n"
            f"  - {len(reminders_data)} reminders\n\n"
            f"Log in with:\n"
            f"  email:    {DEMO_EMAIL}\n"
            f"  password: {DEMO_PASSWORD}\n"
        )


if __name__ == "__main__":
    asyncio.run(seed())
