"""
conftest.py

For tests we don't want to depend on postgres/redis being up, so:
- DATABASE_URL is switched to a local sqlite file
- Celery is set to run tasks eagerly (synchronously, in-process)

These env vars must be set BEFORE config.py / database/db.py are
imported anywhere, hence this happens at the top of conftest.
"""

import os
import sys

# allow `from config import settings` etc. to work when running pytest
# from the backend/ directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"
os.environ["XAI_API_KEY"] = ""  # force fallback path during tests

import pytest
from fastapi.testclient import TestClient

from main import app
from database.db import Base, engine
from workers.celery_app import celery_app

# run celery tasks synchronously for tests - no worker/redis needed
celery_app.conf.task_always_eager = True
celery_app.conf.task_eager_propagates = True


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
  
    if os.path.exists("test.db"):
        os.remove("test.db")


@pytest.fixture
def client():
    return TestClient(app)
