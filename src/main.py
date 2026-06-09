"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.utils.logging import configure_logging
from src.api.routes import systems, classification, evidence, validation, approvals, reporting, dashboard, health

configure_logging()


def create_tables():
    """Auto-create tables on startup (SQLite local dev). Use Alembic for Postgres."""
    from src.db.session import get_engine
    from src.db.base import Base
    from src.db import models  # noqa: F401 — registers all models
    Base.metadata.create_all(bind=get_engine())


create_tables()

app = FastAPI(
    title="AI Governance Platform",
    description="Enterprise AI Governance Platform — IT, Security, DevOps, and Customer AI controls",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(systems.router)
app.include_router(classification.router)
app.include_router(evidence.router)
app.include_router(validation.router)
app.include_router(approvals.router)
app.include_router(reporting.router)
app.include_router(dashboard.router)


@app.get("/")
def root():
    return {"message": "AI Governance Platform API", "docs": "/docs"}
