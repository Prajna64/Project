"""Creates and sets up the Flask app."""

import os

from dotenv import load_dotenv
from flask import Flask

from app import db
from app.routes.menu import menu_bp


def create_app(test_config=None):
    """Build the app. Tests pass test_config to use a temporary database."""
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        RESTAURANT_NAME=os.getenv("RESTAURANT_NAME", "My Restaurant"),
        BASE_URL=os.getenv("BASE_URL", "http://localhost:5000"),
        DATABASE=os.path.join(app.instance_path, "restaurant.db"),
    )
    if test_config:
        app.config.update(test_config)

    # The database file lives in this folder, so it must exist.
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)

    app.teardown_appcontext(db.close_db)
    app.register_blueprint(menu_bp)
    app.add_template_filter(format_rupees, "rupees")
    return app


def format_rupees(paise):
    """Change paise to rupee text: 12000 -> ₹120, 12050 -> ₹120.50"""
    if paise < 0:
        raise ValueError("Price cannot be negative")
    rupees, remaining_paise = divmod(paise, 100)
    if remaining_paise:
        return f"₹{rupees}.{remaining_paise:02d}"
    return f"₹{rupees}"
