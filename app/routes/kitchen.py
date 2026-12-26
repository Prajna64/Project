"""Feature 5: the kitchen login, the dashboard page and its API. Only staff can use them."""

import hmac

from flask import (
    Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
)

from app.kitchen import format_time, get_todays_orders, is_one_step, is_todays_order, move_order
from app.routes.orders import ORDER_TYPES

kitchen_bp = Blueprint("kitchen", __name__)


# --- Login ---

def is_set_up():
    """The dashboard stays closed until both values are in .env."""
    return bool(current_app.config["KITCHEN_PASSWORD"] and current_app.config["SECRET_KEY"])


@kitchen_bp.before_request
def require_login():
    """Runs before every page and API in this file."""
    if request.endpoint == "kitchen.login":
        return None
    if is_set_up() and session.get("is_kitchen_staff"):
        return None
    if request.path.startswith("/api/"):
        return jsonify(message="Please log in again."), 401
    return redirect(url_for("kitchen.login"))


@kitchen_bp.after_request
def do_not_store(response):
    """Stop the browser from keeping kitchen pages, so Back shows nothing after logout."""
    response.headers["Cache-Control"] = "no-store"
    return response


@kitchen_bp.route("/kitchen/login", methods=["GET", "POST"])
def login():
    if not is_set_up():
        return render_template("kitchen_login.html", is_set_up=False), 503
    if request.method == "GET":
        return render_template("kitchen_login.html", is_set_up=True)

    typed = request.form.get("password", "")
    # compare_digest takes the same time for every wrong password, so it gives no hints.
    if not hmac.compare_digest(typed.encode(), current_app.config["KITCHEN_PASSWORD"].encode()):
        return render_template("kitchen_login.html", is_set_up=True, error="Wrong password."), 401
    session["is_kitchen_staff"] = True
    return redirect(url_for("kitchen.show_dashboard"))


@kitchen_bp.post("/kitchen/logout")
def logout():
    session.clear()
    return redirect(url_for("kitchen.login"))


# --- Dashboard ---

@kitchen_bp.get("/kitchen")
def show_dashboard():
    """kitchen.js fills in the orders."""
    return render_template("kitchen.html")


@kitchen_bp.get("/api/kitchen/orders")
def list_orders():
    active, collected = get_todays_orders()
    return jsonify(
        orders=[describe_order(order) for order in active],
        collected=[describe_order(order) for order in collected],
    )


@kitchen_bp.post("/api/kitchen/orders/<int:order_id>/status")
def change_status(order_id):
    """Move an order one step. The screen sends the step it shows and the step it wants."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not is_one_step(data.get("from"), data.get("to")):
        return jsonify(message="This change is not allowed."), 400
    if not is_todays_order(order_id):
        return jsonify(message="This order is not on today's list."), 404
    if not move_order(order_id, data["from"], data["to"]):
        return jsonify(message="This order was already changed. The list is now up to date."), 409
    return jsonify(status=data["to"])


def describe_order(order):
    """Choose what the kitchen sees. Prices and payment details are left out."""
    return {
        "id": order["id"],
        "token": order["token_number"],
        "status": order["status"],
        "order_type": ORDER_TYPES[order["order_type"]],
        "paid_at": format_time(order["paid_at"]),
        "items": order["items"],
    }
