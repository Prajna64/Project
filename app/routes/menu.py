"""Feature 1: shows the menu when a customer scans the counter QR code."""

from flask import Blueprint, render_template

from app.db import get_db

menu_bp = Blueprint("menu", __name__)


@menu_bp.get("/")
def show_menu():
    """The counter QR code opens this page."""
    return render_template("menu.html", categories=get_menu())


@menu_bp.app_errorhandler(404)
def show_not_found(error):
    """Show a friendly page when a link is wrong."""
    return render_template("not_found.html"), 404


def get_menu():
    """Return the categories in order, each with its list of items."""
    rows = get_db().execute(
        """
        SELECT categories.id AS category_id,
               categories.name AS category_name,
               menu_items.*
        FROM menu_items
        JOIN categories ON categories.id = menu_items.category_id
        ORDER BY categories.sort_order, menu_items.id
        """
    ).fetchall()

    # Group the rows by category. A dict keeps the order we add things in.
    categories = {}
    for row in rows:
        category = categories.setdefault(
            row["category_id"],
            {"id": row["category_id"], "name": row["category_name"], "dishes": []},
        )
        category["dishes"].append(row)
    return list(categories.values())
