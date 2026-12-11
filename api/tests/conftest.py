import os

# Doit être fait AVANT d'importer l'app : main.py lit ces variables à l'import.
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

import pytest
from fastapi.testclient import TestClient

from app import main


class FakeCache:
    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, ex=None):
        self.store[key] = value


@pytest.fixture
def client(monkeypatch):
    db = {}

    def fake_query(sql, params=()):
        if sql.startswith("INSERT"):
            code, url = params
            db[code] = url
            return None
        if sql.startswith("SELECT"):
            (code,) = params
            return (db[code],) if code in db else None
        return None

    monkeypatch.setattr(main, "query", fake_query)
    monkeypatch.setattr(main, "cache", FakeCache())
    return TestClient(main.app)