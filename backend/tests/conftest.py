import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

_TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="scs_pytest_"))
_TEST_DB_PATH = _TEST_TMP_DIR / "test_scs.db"

os.environ["SCS_TESTING"] = "1"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-automated-pytest-suite-only-123456"
os.environ["EMAIL_PROVIDER"] = "none"
os.environ["SMS_PROVIDER"] = "none"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.rate_limit import rate_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.services.company_seed import seed_reference_companies


@pytest.fixture(scope="session")
def test_db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    s = TestingSessionLocal()
    seed_reference_companies(s)
    s.close()
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(test_db_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    connection = test_db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db_session):
    rate_limiter.reset()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
