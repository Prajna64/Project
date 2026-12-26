"""Feature 4: creates and reads token numbers. The numbers start again at 1 each day in India."""

from datetime import datetime, timedelta, timezone

from app.db import get_db

INDIA_TIME = timezone(timedelta(hours=5, minutes=30))


def today_in_india():
    """Return today's date in India, such as 2026-12-26."""
    return datetime.now(INDIA_TIME).date().isoformat()


def create_token(order_id):
    """Give the order today's next token number. An order that has a token keeps it.

    Call this only from mark_as_paid, inside its "with db" block. That block makes other
    saves wait, so two orders cannot get the same number.
    """
    today = today_in_india()
    get_db().execute(
        """
        INSERT INTO tokens (order_id, token_date, token_number)
        SELECT ?, ?, COALESCE(MAX(token_number), 0) + 1 FROM tokens WHERE token_date = ?
        ON CONFLICT (order_id) DO NOTHING
        """,
        (order_id, today, today),
    )


def get_token_number(order_id):
    """Return the token number of an order, or None if it has no token."""
    row = get_db().execute(
        "SELECT token_number FROM tokens WHERE order_id = ?", (order_id,)
    ).fetchone()
    return row["token_number"] if row else None
