from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings


engine = create_engine(
    settings.DATABASE_URL,

    # Verify connections before using them
    pool_pre_ping=True,

    # Recycle stale connections
    pool_recycle=3600,

    # Connection pool settings
    pool_size=10,
    max_overflow=20,

    # SQLAlchemy 2.x mode
    future=True,

    # Set to True for SQL debugging
    echo=False
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)


def get_db():
    """
    FastAPI dependency for DB sessions.
    """

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()