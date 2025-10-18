"""Database initialization and session management."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from config import settings
from db.models import Base

# Database configuration based on DB type
is_postgres = "postgresql" in settings.database_url
is_sqlite = "sqlite" in settings.database_url

# Connection arguments
connect_args = {}
pool_args = {}

if is_sqlite:
    connect_args = {"check_same_thread": False}
    pool_args = {}
elif is_postgres:
    # PostgreSQL connection pooling for production
    pool_args = {
        "poolclass": QueuePool,
        "pool_size": 20,  # Concurrent connections
        "max_overflow": 10,  # Extra connections when pool is full
        "pool_pre_ping": True,  # Verify connections before using
        "pool_recycle": 3600,  # Recycle connections after 1 hour
    }
    connect_args = {
        "connect_timeout": 10,
        "options": "-c timezone=utc"
    }

# Create engine with appropriate configuration
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    echo=False,  # Set to True for SQL debugging
    **pool_args
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    """Dependency for FastAPI to get DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

