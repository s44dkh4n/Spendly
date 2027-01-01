"""Shared test setup. Tests never touch spendly.db."""

import os
import tempfile

import pytest

from database import db

# Importing app creates and seeds the database, so redirect it first.
db.DB_PATH = os.path.join(tempfile.mkdtemp(), "import.db")

from app import app as flask_app  # noqa: E402
from tests.helpers import add_user, sign_in  # noqa: E402


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    monkeypatch.setitem(flask_app.config, "TESTING", True)
    # forms are posted without a token; test_csrf.py turns the check back on
    monkeypatch.setitem(flask_app.config, "CSRF_ENABLED", False)
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user_id(app):
    return add_user()


@pytest.fixture
def auth_client(client, user_id):
    assert sign_in(client).status_code == 302, "Login failed"
    return client
