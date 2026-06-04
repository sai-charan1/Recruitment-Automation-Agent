"""Backend API smoke tests."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_get_questions() -> None:
    resp = client.get("/api/questions", params={"role": "engineer", "limit": 3})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["questions"]) == 3


def test_get_candidates_empty() -> None:
    resp = client.get("/api/candidates")
    assert resp.status_code == 200
    assert isinstance(resp.json(), dict)
