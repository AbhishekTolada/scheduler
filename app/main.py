from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine
from app.models import Base
from app.api.jobs import router as jobs_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application startup/shutdown lifecycle.

    Since we're not using Alembic, create tables automatically
    during startup if they do not exist.
    """

    Base.metadata.create_all(bind=engine)

    yield

    # Shutdown logic can be added here if needed.


app = FastAPI(
    title="Distributed Async Interview Scheduler Engine",
    version="1.0.0",
    description=(
        "A distributed interview scheduling system using "
        "FastAPI, PostgreSQL, Redis and Celery."
    ),
    lifespan=lifespan
)


# Routers
app.include_router(jobs_router)


@app.get(
    "/",
    tags=["System"]
)
async def root():
    return {
        "message": "Interview Scheduler API Running",
        "version": "1.0.0"
    }


@app.get(
    "/health",
    tags=["System"]
)
async def health():
    return {
        "status": "healthy"
    }