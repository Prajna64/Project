"""Shared test setup. Every test gets its own temporary database."""

import pytest

from app import create_app
from scripts.seed_data import seed


@pytest.fixture
def empty_app(tmp_path):
    """An app whose database has no tables yet."""
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "BASE_URL": "http://example.test/",
        "RESTAURANT_NAME": "Test Restaurant",
    })


@pytest.fixture
def app(empty_app):
    """An app with the sample menu loaded."""
    with empty_app.app_context():
        seed()
    return empty_app
