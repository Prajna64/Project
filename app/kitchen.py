"""Feature 5: reads and changes the kitchen progress of paid orders."""

from datetime import datetime, timezone

from app import tokens
from app.db import get_db

STEPS = ["new", "preparing", "ready", "collected"]
RECENTLY_COLLECTED = 10  # how many collected orders the screen shows, so staff can undo

# What the customer reads on the order page
CUSTOMER_MESSAGES = {
    "new": "Order received",
    "preparing": "Preparing your food",
    "ready": "Ready. Please collect it at the counter.",
    "collected": "Collected",
}

# Only paid orders with one of today's tokens belong on the kitchen screen.
TODAYS_ORDERS = """
    FROM orders
    JOIN tokens ON tokens.order_id = orders.id
    JOIN payments ON payments.order_id = orders.id
    LEFT JOIN kitchen_orders ON kitchen_orders.order_id = orders.id
    WHERE orders.status = 'paid' AND tokens.token_date = ?
"""


def get_kitchen_status(order_id):
    """Return the step of a paid order."""
    row = get_db().execute(
        "SELECT status FROM kitchen_orders WHERE order_id = ?", (order_id,)
    ).fetchone()
    return row["status"] if row else "new"


def get_todays_orders():
    """Return (orders still in the kitchen, recently collected orders)."""
    today = tokens.today_in_india()
    rows = get_db().execute(
        f"""
        SELECT orders.id, orders.order_type, tokens.token_number, payments.paid_at,
               COALESCE(kitchen_orders.status, 'new') AS status, kitchen_orders.updated_at
        {TODAYS_ORDERS}
        ORDER BY tokens.token_number
        """,
        (today,),
    ).fetchall()
    active = [row for row in rows if row["status"] != "collected"]
    collected = [row for row in rows if row["status"] == "collected"]
    collected.sort(key=lambda row: row["updated_at"], reverse=True)  # latest first
    return add_items(active), add_items(collected[:RECENTLY_COLLECTED])


def add_items(rows):
    """Return the orders as dictionaries, each with its list of items."""
    orders = {row["id"]: {**dict(row), "items": []} for row in rows}
    marks = ", ".join("?" for _ in orders)
    items = get_db().execute(
        f"SELECT order_id, item_name, quantity FROM order_items WHERE order_id IN ({marks}) ORDER BY id",
        list(orders),
    )
    for item in items:
        orders[item["order_id"]]["items"].append(
            {"name": item["item_name"], "quantity": item["quantity"]}
        )
    return list(orders.values())


def is_todays_order(order_id):
    """Return True if this paid order belongs on today's kitchen screen."""
    row = get_db().execute(
        f"SELECT 1 {TODAYS_ORDERS} AND orders.id = ?", (tokens.today_in_india(), order_id)
    ).fetchone()
    return row is not None


def is_one_step(from_status, to_status):
    """Return True for one step forward, or one step back (Undo)."""
    if from_status not in STEPS or to_status not in STEPS:
        return False
    return abs(STEPS.index(from_status) - STEPS.index(to_status)) == 1


def move_order(order_id, from_status, to_status):
    """Move the order only if it is still at from_status. Returns False if it is not.

    The check and the change are one database step, so a double tap cannot move it twice.
    """
    db = get_db()
    with db:
        db.execute(
            "INSERT INTO kitchen_orders (order_id) VALUES (?) ON CONFLICT (order_id) DO NOTHING",
            (order_id,),
        )
        changed = db.execute(
            """
            UPDATE kitchen_orders SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE order_id = ? AND status = ?
            """,
            (to_status, order_id, from_status),
        ).rowcount
    return changed == 1


def format_time(utc_text):
    """Change a UTC time from the database to India time, such as 7:05 PM."""
    utc_time = datetime.strptime(utc_text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return utc_time.astimezone(tokens.INDIA_TIME).strftime("%I:%M %p").lstrip("0")
