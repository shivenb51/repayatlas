"""Tests run against their own database (repayatlas_test), seeded with the same generator."""
import os

TEST_URL = os.getenv("TEST_DATABASE_URL", "postgresql://repayatlas:repayatlas@localhost:5432/repayatlas_test")
os.environ["DATABASE_URL"] = TEST_URL          # must be set before the app is imported

import pytest
from fastapi.testclient import TestClient

from app.config import AS_OF
from app.main import app
from seed.generate import generate
from seed.run import DEMO_PASSWORD, seed_database


@pytest.fixture(scope="session")
def tables():
    """The raw synthetic rows, used to recompute KPIs independently of the app's SQL."""
    return generate(1000, 42, AS_OF)


@pytest.fixture(scope="session")
def client(tables):
    """One freshly seeded database per run. test_kpis only reads; test_workflow, which runs after it, writes."""
    frames = {k: v.copy() for k, v in tables.items()}
    for frame in frames.values():
        for col in ("case_id", "agent_id"):
            if col in frame:
                frame[col] = frame[col].astype("Int64")
    seed_database(TEST_URL, frames)
    with TestClient(app) as c:
        yield c


def _login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "password": DEMO_PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def manager(client):
    return _login(client, "manager@repayatlas.demo")


@pytest.fixture(scope="session")
def agent(client):
    return _login(client, "rhea@repayatlas.demo")          # agent id 1
