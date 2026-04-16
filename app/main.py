"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import (
    applications,
    auth,
    companies,
    interviews,
    reminders,
    stats,
)

settings = get_settings()

app = FastAPI(
    title="Job Application Tracker API",
    description=(
        "A REST API to track job applications, interviews, and reminders. "
        "Built as a portfolio project. Source: github.com/NafisaIslam"
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(applications.router)
app.include_router(interviews.nested_router)
app.include_router(interviews.router)
app.include_router(reminders.nested_router)
app.include_router(reminders.router)
app.include_router(stats.router)
