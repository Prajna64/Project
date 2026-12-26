"""Practice server: the same app with a pretend payment. No real or test money moves.

Run with: python -m scripts.practice_server
It uses its own database and opens only on this computer. The real app never uses this file.
"""

import hashlib
import hmac
import secrets
from pathlib import Path

from flask import abort, jsonify, request, send_file

from app import create_app, razorpay_api
from scripts.seed_data import seed

PRACTICE_SECRET = "practice-only"
PRACTICE_KITCHEN_PASSWORD = "practice-kitchen"
PRACTICE_DATABASE = Path(__file__).resolve().parent.parent / "instance" / "practice.db"
CHECKOUT_FILE = Path(__file__).resolve().parent / "practice_checkout.js"
REAL_CHECKOUT = "https://checkout.razorpay.com/v1/checkout.js"


def create_practice_app(database=PRACTICE_DATABASE):
    """Build the app, then replace Razorpay with a pretend one."""
    app = create_app({
        "DATABASE": str(database),
        "RESTAURANT_NAME": "PRACTICE Restaurant",
        "RAZORPAY_KEY_ID": "rzp_test_practice",
        "RAZORPAY_KEY_SECRET": PRACTICE_SECRET,
        "KITCHEN_PASSWORD": PRACTICE_KITCHEN_PASSWORD,
        "SECRET_KEY": PRACTICE_SECRET,
    })
    amounts = {}   # pretend Razorpay order id -> amount
    payments = {}  # pretend Razorpay order id -> list of payment attempts

    def create_order(amount_paise, receipt):
        razorpay_order_id = f"order_{receipt}"
        amounts[razorpay_order_id] = amount_paise
        return razorpay_order_id

    def get_payments(razorpay_order_id):
        return payments.get(razorpay_order_id, [])

    razorpay_api.create_razorpay_order = create_order
    razorpay_api.get_razorpay_payments = get_payments

    @app.get("/practice/checkout.js")
    def practice_checkout():
        return send_file(CHECKOUT_FILE, mimetype="text/javascript")

    @app.post("/practice/pay")
    def practice_pay():
        """Acts like Razorpay when the customer taps Pay or Fail in the pretend window."""
        data = request.get_json()
        razorpay_order_id = data["order_id"]
        if razorpay_order_id not in amounts:
            abort(404)  # the practice server was restarted after this payment was started
        payment_id = f"pay_{secrets.token_hex(8)}"
        payments.setdefault(razorpay_order_id, []).append({
            "id": payment_id,
            "order_id": razorpay_order_id,
            "amount": amounts[razorpay_order_id],
            "currency": "INR",
            "status": "captured" if data["success"] else "failed",
        })
        text = f"{razorpay_order_id}|{payment_id}"
        return jsonify(
            razorpay_payment_id=payment_id,
            razorpay_order_id=razorpay_order_id,
            razorpay_signature=hmac.new(
                PRACTICE_SECRET.encode(), text.encode(), hashlib.sha256
            ).hexdigest(),
        )

    @app.after_request
    def use_practice_window(response):
        """Make the order page load the pretend payment window."""
        if response.mimetype == "text/html":
            page = response.get_data(as_text=True)
            response.set_data(page.replace(REAL_CHECKOUT, "/practice/checkout.js"))
        return response

    with app.app_context():
        seed()
    return app


if __name__ == "__main__":
    print("PRACTICE server: payments are pretend.")
    print(f"Kitchen: http://127.0.0.1:5001/kitchen  Password: {PRACTICE_KITCHEN_PASSWORD}")
    # 127.0.0.1 means that only this computer can open it.
    create_practice_app().run(host="127.0.0.1", port=5001)
