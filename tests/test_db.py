"""Tests for app/db.py: get_db, close_db and create_tables."""

import sqlite3

import pytest

from app.db import close_db, create_tables, get_db


# --- get_db ---

def test_get_db_returns_rows_with_column_names(empty_app):
    with empty_app.app_context():
        assert get_db().execute("SELECT 5 AS answer").fetchone()["answer"] == 5


def test_get_db_reuses_one_connection_per_request(empty_app):
    with empty_app.app_context():
        first = get_db()
        assert get_db() is first
    with empty_app.app_context():
        assert get_db() is not first


def test_get_db_fails_when_file_cannot_be_opened(empty_app, tmp_path):
    empty_app.config["DATABASE"] = str(tmp_path)  # a folder, not a file
    with empty_app.app_context(), pytest.raises(sqlite3.OperationalError):
        get_db()


# --- close_db ---

def test_close_db_closes_the_connection(empty_app):
    with empty_app.app_context():
        connection = get_db()
        close_db()
        with pytest.raises(sqlite3.ProgrammingError):
            connection.execute("SELECT 1")


def test_close_db_is_safe_when_nothing_is_open(empty_app):
    with empty_app.app_context():
        close_db()
        close_db()


def test_connection_closes_even_when_the_request_fails(empty_app):
    with pytest.raises(RuntimeError):
        with empty_app.app_context():
            connection = get_db()
            raise RuntimeError("something went wrong")
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")


# --- create_tables ---

def test_create_tables_creates_all_tables(empty_app):
    with empty_app.app_context():
        create_tables()
        rows = get_db().execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        assert {row["name"] for row in rows} == {
            "categories", "menu_items", "orders", "order_items", "payments", "tokens",
            "kitchen_orders", "order_bills",
        }


def test_create_tables_again_keeps_existing_data(app):
    with app.app_context():
        create_tables()
        count = get_db().execute("SELECT COUNT(*) FROM menu_items").fetchone()[0]
        assert count == 12


@pytest.mark.parametrize("category_id, price", [
    (1, 0),       # price must be more than zero
    (1, -100),    # price cannot be negative
    (999, 5000),  # category does not exist
])
def test_database_rejects_wrong_menu_items(app, category_id, price):
    with app.app_context(), pytest.raises(sqlite3.IntegrityError):
        get_db().execute(
            "INSERT INTO menu_items (category_id, name, price_paise, is_veg)"
            " VALUES (?, 'Bad item', ?, 1)",
            (category_id, price),
        )
