"""Tests for scripts/seed_data.py: seed."""

import sqlite3

import pytest

from app.db import get_db
from scripts import seed_data


def read_everything(app):
    with app.app_context():
        return [
            [tuple(row) for row in get_db().execute(f"SELECT * FROM {table}")]
            for table in ("categories", "menu_items")
        ]


def test_seed_loads_all_sample_data(app):
    assert [len(rows) for rows in read_everything(app)] == [4, 12]


def test_seed_saves_price_in_paise(app):
    with app.app_context():
        row = get_db().execute(
            "SELECT price_paise FROM menu_items WHERE name = 'Veg Manchurian'").fetchone()
    assert row["price_paise"] == 14000


def test_seed_twice_changes_nothing(app):  # AC7
    before = read_everything(app)
    with app.app_context():
        seed_data.seed()
    assert read_everything(app) == before


def test_seed_with_wrong_price_fails_and_saves_nothing(empty_app, monkeypatch):
    monkeypatch.setattr(seed_data, "SAMPLE_MENU", {
        "Starters": [("Good", "", 100, 1, 1), ("Bad price", "", -5, 1, 1)]})
    with empty_app.app_context(), pytest.raises(sqlite3.IntegrityError):
        seed_data.seed()
    assert read_everything(empty_app) == [[], []]
