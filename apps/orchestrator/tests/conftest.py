from __future__ import annotations

import os
import shutil
from pathlib import Path
from tempfile import gettempdir

import pytest
from fastapi.testclient import TestClient

DB_FILE = Path(gettempdir()) / "charlotte-phase02-tests.sqlite3"
SECOND_BRAIN_ROOT = Path(gettempdir()) / "charlotte-phase02-second-brain"
SANDBOX_ROOT = Path(gettempdir()) / "charlotte-phase02-sandbox"

if DB_FILE.exists():
    DB_FILE.unlink()
if SECOND_BRAIN_ROOT.exists():
    shutil.rmtree(SECOND_BRAIN_ROOT)
if SANDBOX_ROOT.exists():
    shutil.rmtree(SANDBOX_ROOT)

os.environ.setdefault("DATABASE_URL", f"sqlite+pysqlite:///{DB_FILE}")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("OPENROUTER_API_KEY", "test-key")
os.environ.setdefault("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
os.environ.setdefault("OPENROUTER_DEFAULT_MODEL", "openai/gpt-4.1-mini")
os.environ.setdefault("LANGSMITH_ENABLED", "false")
os.environ.setdefault("LANGSMITH_API_KEY", "")
os.environ.setdefault("SECOND_BRAIN_ENABLED", "true")
os.environ.setdefault("SECOND_BRAIN_STORE_PATH", str(SECOND_BRAIN_ROOT))
os.environ.setdefault("SANDBOX_PROVIDER", "local")
os.environ.setdefault("SANDBOX_ROOT", str(SANDBOX_ROOT))
os.environ.setdefault("ENABLE_INTERNAL_CONTROL_API", "true")
os.environ.setdefault("LOG_LEVEL", "debug")
os.environ.setdefault("ENVIRONMENT", "test")

from charlotte.config.settings import get_settings

get_settings.cache_clear()

from charlotte.main import app
from charlotte.persistence.db import Base, SessionLocal, engine


@pytest.fixture(autouse=True)
def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    if SECOND_BRAIN_ROOT.exists():
        shutil.rmtree(SECOND_BRAIN_ROOT)
    if SANDBOX_ROOT.exists():
        shutil.rmtree(SANDBOX_ROOT)
    yield


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
