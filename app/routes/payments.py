"""Feature 3: starts a payment, checks it with Razorpay and marks the order as paid.
Marking an order as paid also creates its token (Feature 4).

The phone is never trusted: the amount comes from our database and the result from Razorpay.
"""

import re
import sqlite3

from flask import Blueprint, current_app, jsonify, request

from app import razorpay_api
from app.db import get_db
from app.razorpay_api import PaymentError
from app.tokens import create_token

payments_bp = Blueprint("payments", __name__)

PAID = "paid"                # the money is received
PROCESSING = "processing"    # the customer paid, but Razorpay has not finished yet
PENDING = "pending_payment"  # nothing is paid


@payments_bp.errorhandler(PaymentError)
def show_payment_error(error):
    return jsonify(message=error.message), error.status


# --- API ---

@payments_bp.post("/api/orders/<public_id>/payment")
def start_payment(public_id):
    """Return what the phone needs to open the Razorpay window."""
    order = get_order(public_id)
    payment = get_payment(order["id"])

    # The customer may have paid already, for example just before the internet stopped.
    status = update_payment_status(order, payment)
    if status == PAID:
        return jsonify(status=PAID, message="This order is already paid."), 409
    if status == PROCESSING:
        return jsonify(
            status=PROCESSING, message="Your payment is being processed. Please do not pay again."
        ), 409

    check_can_be_paid(order)
    if payment is None:
        payment = create_payment(order)
    return jsonify(
        key_id=current_app.config["RAZORPAY_KEY_ID"],
        razorpay_order_id=payment["razorpay_order_id"],
        amount=payment["amount_paise"],
        currency="INR",
    )


@payments_bp.post("/api/orders/<public_id>/payment/verify")
def verify_payment(public_id):
    """The phone calls this after the Razorpay window says the payment succeeded."""
    order = get_order(public_id)
    if order["status"] == PAID:
        return jsonify(status=PAID)

    payment = get_payment(order["id"])
    payment_id, signature = read_payment_result(payment)
    # The Razorpay order id comes from our database, so a payment for another order fails here.
    if not razorpay_api.is_signature_correct(payment["razorpay_order_id"], payment_id, signature):
        raise PaymentError("We could not confirm this payment.", 400)

    status = update_payment_status(order, payment)
    # The signature proves the customer paid, so never ask them to pay again here.
    return jsonify(status=PAID if status == PAID else PROCESSING)


@payments_bp.post("/api/orders/<public_id>/payment/check")
def check_payment(public_id):
    """Ask Razorpay again. Used when the phone lost the internet or was closed."""
    order = get_order(public_id)
    return jsonify(status=update_payment_status(order, get_payment(order["id"])))


# --- Helper functions ---

def get_order(public_id):
    order = get_db().execute(
        "SELECT * FROM orders WHERE public_id = ?", (public_id,)
    ).fetchone()
    if order is None:
        raise PaymentError("We could not find this order.", 404)
    return order


def get_payment(order_id):
    """Return the payment row of an order, or None if payment was never started."""
    return get_db().execute("SELECT * FROM payments WHERE order_id = ?", (order_id,)).fetchone()


def read_payment_result(payment):
    """Check the data sent by the phone and return (payment id, signature)."""
    data = request.get_json(silent=True)
    if payment is None or not isinstance(data, dict):
        raise PaymentError("We could not confirm this payment.", 400)
    payment_id = data.get("razorpay_payment_id")
    signature = data.get("razorpay_signature")
    if (
        data.get("razorpay_order_id") != payment["razorpay_order_id"]
        or not isinstance(payment_id, str)
        or not re.fullmatch(r"pay_[A-Za-z0-9]{1,40}", payment_id)
        or not isinstance(signature, str)
        or not re.fullmatch(r"[0-9a-f]{64}", signature)
    ):
        raise PaymentError("We could not confirm this payment.", 400)
    return payment_id, signature


def check_can_be_paid(order):
    """Stop a payment for an order that is too old or has a sold-out item."""
    minutes = current_app.config["PAYMENT_TIME_LIMIT_MINUTES"]
    is_too_old = get_db().execute(
        "SELECT ? < datetime('now', ?)", (order["created_at"], f"-{minutes} minutes")
    ).fetchone()[0]
    if is_too_old:
        raise PaymentError(
            f"This order is more than {minutes} minutes old. Please start a new order.", 409
        )

    sold_out = get_db().execute(
        """
        SELECT order_items.item_name
        FROM order_items
        JOIN menu_items ON menu_items.id = order_items.menu_item_id
        WHERE order_items.order_id = ? AND menu_items.is_available = 0
        ORDER BY order_items.id
        """,
        (order["id"],),
    ).fetchall()
    if sold_out:
        names = ", ".join(row["item_name"] for row in sold_out)
        raise PaymentError(f"Sold out: {names}. Please start a new order.", 409)


def create_payment(order):
    """Create the Razorpay order and save it. An order never gets more than one."""
    razorpay_order_id = razorpay_api.create_razorpay_order(order["total_paise"], order["public_id"])
    db = get_db()
    try:
        with db:
            db.execute(
                "INSERT INTO payments (order_id, razorpay_order_id, amount_paise) VALUES (?, ?, ?)",
                (order["id"], razorpay_order_id, order["total_paise"]),
            )
    except sqlite3.IntegrityError:
        # Two taps arrived together and the other one was saved first. Use that one.
        if get_payment(order["id"]) is None:
            raise
    return get_payment(order["id"])


def update_payment_status(order, payment):
    """Ask Razorpay about the payment, save it if the money is received, and return the status."""
    if order["status"] == PAID:
        return PAID
    if payment is None:
        return PENDING

    status = PENDING
    for attempt in razorpay_api.get_razorpay_payments(payment["razorpay_order_id"]):
        if not is_for_this_payment(attempt, payment):
            continue
        if attempt["status"] == "captured":
            mark_as_paid(order["id"], attempt["id"])
            return PAID
        if attempt["status"] == "authorized":
            status = PROCESSING
    return status


def is_for_this_payment(attempt, payment):
    """The payment must be for our Razorpay order and for exactly our total in INR."""
    return (
        attempt["order_id"] == payment["razorpay_order_id"]
        and attempt["amount"] == payment["amount_paise"]
        and attempt["currency"] == "INR"
    )


def mark_as_paid(order_id, razorpay_payment_id):
    """Save the payment id, the "paid" status and the token together. Doing it again changes nothing."""
    db = get_db()
    with db:  # saves everything, or nothing if there is an error
        db.execute(
            """
            UPDATE payments SET razorpay_payment_id = ?, paid_at = CURRENT_TIMESTAMP
            WHERE order_id = ? AND paid_at IS NULL
            """,
            (razorpay_payment_id, order_id),
        )
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (PAID, order_id))
        create_token(order_id)
