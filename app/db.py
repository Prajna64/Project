"""Small helper functions for the SQLite database."""

import sqlite3

from flask import current_app, g


def get_db():
    """Return the database connection, opening it once per request."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # lets us write row["name"]
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    """Close the connection. Flask calls this when a request ends."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def create_tables():
    """Create the database tables if they do not exist yet."""
    with current_app.open_resource("schema.sql", mode="r", encoding="utf-8") as file:
        get_db().executescript(file.read())
