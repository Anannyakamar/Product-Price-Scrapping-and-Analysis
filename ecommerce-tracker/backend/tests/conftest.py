"""Pytest fixtures with an isolated SQLite test database."""

import os
import tempfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.connection import Base, get_db
import main


@pytest.fixture()
def test_db():
    """Create a fresh temporary SQLite database per test."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(
        f"sqlite:///{path}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db
    yield TestingSessionLocal
    main.app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(path):
        os.remove(path)


@pytest.fixture()
def client(test_db):
    """FastAPI TestClient backed by the isolated test database."""
    with TestClient(main.app) as c:
        yield c
