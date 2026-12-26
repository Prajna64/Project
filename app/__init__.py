"""Creates and sets up the Flask app."""

import os

from dotenv import load_dotenv
from flask import Flask

from app import db
from app.money import format_rupees
from app.routes.kitchen import kitchen_bp
from app.routes.menu import menu_bp
from app.routes.orders import orders_bp
from app.routes.payments import payments_bp


def create_app(test_config=None):
    """Build the app. Tests pass test_config to use a temporary database."""
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        RESTAURANT_NAME=os.getenv("RESTAURANT_NAME", "My Restaurant"),
        BASE_URL=os.getenv("BASE_URL", "http://localhost:5000"),
        DATABASE=os.path.join(app.instance_path, "restaurant.db"),
        MAX_ITEM_QUANTITY=10,  # the most a customer can order of one item
        PAYMENT_TIME_LIMIT_MINUTES=30,  # an older order cannot be paid
        RAZORPAY_KEY_ID=os.getenv("RAZORPAY_KEY_ID", "").strip(),
        RAZORPAY_KEY_SECRET=os.getenv("RAZORPAY_KEY_SECRET", "").strip(),
        KITCHEN_PASSWORD=os.getenv("KITCHEN_PASSWORD", "").strip(),
        SECRET_KEY=os.getenv("SECRET_KEY", "").strip(),  # signs the kitchen login cookie
        SESSION_COOKIE_SAMESITE="Strict",  # other websites cannot use the login
    )
    if test_config:
        app.config.update(test_config)

    # The database file lives in this folder, so it must exist.
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)

    app.teardown_appcontext(db.close_db)
    app.register_blueprint(menu_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(kitchen_bp)
    app.add_template_filter(format_rupees, "rupees")
    return app
