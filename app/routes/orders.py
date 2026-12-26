"""Feature 2: the cart page, and saving an order as "pending payment".
Feature 6 adds the takeaway charge to the total, and the bill to the order page.

The phone sends only item ids and quantities. Every name and price comes from our database.
"""

import re
import secrets
import sqlite3

from flask import Blueprint, abort, current_app, jsonify, render_template, request, url_for

from app.bill import TAKEAWAY_CHARGE_PAISE, charge_per_piece, get_bill, save_bill
from app.db import get_db
from app.kitchen import CUSTOMER_MESSAGES, get_kitchen_status
from app.money import format_rupees
from app.tokens import get_token_number

orders_bp = Blueprint("orders", __name__)

ORDER_TYPES = {"eat_here": "Eat here", "takeaway": "Takeaway"}


class CartError(Exception):
    """A problem we can explain to the customer."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


@orders_bp.errorhandler(CartError)
def show_cart_error(error):
    return jsonify(message=error.message), error.status


# --- Pages and API ---

@orders_bp.get("/cart")
def show_cart():
    """The cart is stored on the phone, so cart_page.js fills in the items."""
    return render_template(
        "cart.html", order_types=ORDER_TYPES, takeaway_charge=TAKEAWAY_CHARGE_PAISE
    )


@orders_bp.post("/api/cart")
def preview_cart():
    """Return names, prices, the takeaway charge and the total for a cart. Saves nothing."""
    data = read_json()
    lines, items_total = price_cart(read_quantities(data))
    # The customer may not have chosen yet. Then there is no charge, and confirming is refused.
    order_type = data.get("order_type")
    pieces = count_pieces(lines)
    charge = charge_per_piece(order_type) * pieces
    return jsonify(
        lines=[
            {
                "id": line["id"],
                "name": line["name"],
                "quantity": line["quantity"],
                "unit_price": format_rupees(line["unit_price_paise"]),
                "line_total": format_rupees(line["unit_price_paise"] * line["quantity"]),
                "problem": line["problem"],
            }
            for line in lines
        ],
        items_total=format_rupees(items_total),
        # "" means that no charge line is shown
        takeaway_label=takeaway_label(pieces, charge_per_piece(order_type)) if charge else "",
        takeaway_charge=format_rupees(charge),
        total=format_rupees(items_total + charge),
    )


@orders_bp.post("/api/orders")
def create_order():
    """Save the order and return the link of its page."""
    data = read_json()
    quantities = read_quantities(data)

    order_type = data.get("order_type")
    if not isinstance(order_type, str) or order_type not in ORDER_TYPES:
        raise CartError("Please choose Eat here or Takeaway.")

    checkout_key = data.get("checkout_key")
    if not isinstance(checkout_key, str) or not re.fullmatch(r"[A-Za-z0-9]{16,64}", checkout_key):
        raise CartError("Something is wrong with this cart. Please refresh the page.")

    public_id, is_new = save_order(quantities, order_type, checkout_key)
    order_url = url_for("orders.show_order", public_id=public_id)
    return jsonify(order_url=order_url), 201 if is_new else 200


@orders_bp.get("/orders/<public_id>")
def show_order(public_id):
    order = get_db().execute(
        "SELECT * FROM orders WHERE public_id = ?", (public_id,)
    ).fetchone()
    if order is None:
        abort(404)
    items = get_db().execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order["id"],)
    ).fetchall()
    payment = get_db().execute(
        "SELECT id FROM payments WHERE order_id = ?", (order["id"],)
    ).fetchone()
    kitchen_status = get_kitchen_status(order["id"])
    bill = get_bill(order)
    pieces = sum(item["quantity"] for item in items)
    return render_template(
        "order.html",
        order=order,
        items=items,
        bill=bill,
        takeaway_label=takeaway_label(pieces, bill["charge_per_piece_paise"]) if bill else "",
        order_type=ORDER_TYPES[order["order_type"]],
        is_paid=order["status"] == "paid",
        payment_started=payment is not None,
        token_number=get_token_number(order["id"]),
        kitchen_status=kitchen_status,
        kitchen_message=CUSTOMER_MESSAGES[kitchen_status],
    )


@orders_bp.get("/api/orders/<public_id>/status")
def show_kitchen_status(public_id):
    """Tell the customer's order page which step the kitchen is at."""
    order = get_db().execute(
        "SELECT id FROM orders WHERE public_id = ? AND status = 'paid'", (public_id,)
    ).fetchone()
    if order is None:
        return jsonify(message="We could not find this paid order."), 404
    status = get_kitchen_status(order["id"])
    return jsonify(status=status, message=CUSTOMER_MESSAGES[status])


# --- Helper functions ---

def read_json():
    """Return the data sent by the phone. It must be a JSON object."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise CartError("We could not read your cart. Please refresh the page.")
    return data


def read_quantities(data):
    """Check the items and return {item id: quantity}. Anything else sent is ignored."""
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise CartError("Your cart is empty.")

    limit = current_app.config["MAX_ITEM_QUANTITY"]
    quantities = {}
    for item in items:
        # "type(x) is int" also refuses True and 1.5
        if not isinstance(item, dict) or type(item.get("id")) is not int or item["id"] in quantities:
            raise CartError("We could not read your cart. Please refresh the page.")
        quantity = item.get("quantity")
        if type(quantity) is not int or not 1 <= quantity <= limit:
            raise CartError(f"The quantity of each item must be from 1 to {limit}.")
        quantities[item["id"]] = quantity
    return quantities


def price_cart(quantities):
    """Return the cart lines and the items total in paise, using prices from our database.

    A line that cannot be ordered has a "problem" and is not part of the total.
    """
    menu = {row["id"]: row for row in get_db().execute("SELECT * FROM menu_items")}
    lines = []
    total_paise = 0
    for item_id, quantity in quantities.items():
        item = menu.get(item_id)
        if item is None:
            name, price, problem = "Unknown item", 0, "No longer on the menu"
        else:
            name, price = item["name"], item["price_paise"]
            problem = None if item["is_available"] else "Not available"
        if problem is None:
            total_paise += price * quantity
        lines.append({
            "id": item_id,
            "name": name,
            "quantity": quantity,
            "unit_price_paise": price,
            "problem": problem,
        })
    return lines, total_paise


def count_pieces(lines):
    """Count the pieces that can be ordered: 2 dosas and 1 coffee are 3 pieces."""
    return sum(line["quantity"] for line in lines if not line["problem"])


def takeaway_label(pieces, charge_paise):
    return f"Takeaway charge ({pieces} × {format_rupees(charge_paise)})"


def save_order(quantities, order_type, checkout_key):
    """Save the order with its items and bill. Returns (public_id, is_new).

    The same checkout key always gives the same order, so a double tap is safe.
    """
    existing_id = find_order_by_key(checkout_key)
    if existing_id:
        return existing_id, False

    lines, items_total = price_cart(quantities)
    problem_names = [line["name"] for line in lines if line["problem"]]
    if problem_names:
        raise CartError(
            f"You cannot order this now: {', '.join(problem_names)}. Please remove it.", 409
        )

    takeaway_charge = charge_per_piece(order_type) * count_pieces(lines)
    total_paise = items_total + takeaway_charge
    public_id = secrets.token_urlsafe(16)
    db = get_db()
    try:
        with db:  # saves everything, or nothing if there is an error
            order_id = db.execute(
                """
                INSERT INTO orders (public_id, checkout_key, order_type, total_paise)
                VALUES (?, ?, ?, ?)
                """,
                (public_id, checkout_key, order_type, total_paise),
            ).lastrowid
            db.executemany(
                """
                INSERT INTO order_items
                    (order_id, menu_item_id, item_name, unit_price_paise, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (order_id, line["id"], line["name"], line["unit_price_paise"], line["quantity"])
                    for line in lines
                ],
            )
            save_bill(order_id, order_type, takeaway_charge, total_paise)
    except sqlite3.IntegrityError:
        # Two taps arrived at the same moment and the other one was saved first.
        existing_id = find_order_by_key(checkout_key)
        if existing_id is None:
            raise
        return existing_id, False
    return public_id, True


def find_order_by_key(checkout_key):
    """Return the public id of the order with this checkout key, or None."""
    row = get_db().execute(
        "SELECT public_id FROM orders WHERE checkout_key = ?", (checkout_key,)
    ).fetchone()
    return row["public_id"] if row else None
