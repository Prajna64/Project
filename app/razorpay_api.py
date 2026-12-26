"""Talks to Razorpay. This is the only file that uses the Razorpay Key Secret."""

import razorpay
import requests
from flask import current_app
from razorpay.errors import (
    BadRequestError, GatewayError, ServerError, SignatureVerificationError,
)

TIMEOUT_SECONDS = 10
RAZORPAY_ERRORS = (
    BadRequestError, GatewayError, ServerError, requests.RequestException, ValueError,
)


class PaymentError(Exception):
    """A payment problem we can explain to the customer."""

    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


def get_client():
    """Return a Razorpay client. Only test keys are allowed, so no real money can move."""
    key_id = current_app.config["RAZORPAY_KEY_ID"]
    key_secret = current_app.config["RAZORPAY_KEY_SECRET"]
    if not key_id.startswith("rzp_test_") or not key_secret:
        current_app.logger.error("Add the Razorpay TEST keys to .env and restart the app.")
        raise PaymentError("Online payment is not ready yet. Please ask at the counter.", 503)
    return razorpay.Client(auth=(key_id, key_secret))


def create_razorpay_order(amount_paise, receipt):
    """Create an order at Razorpay and return its id."""
    data = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": receipt,
        # Take the money automatically. If the bank answers more than 30 minutes late,
        # Razorpay returns the money to the customer.
        "payment": {
            "capture": "automatic",
            "capture_options": {
                "automatic_expiry_period": 30,
                "manual_expiry_period": 30,
                "refund_speed": "normal",
            },
        },
    }
    client = get_client()
    try:
        return client.order.create(data, timeout=TIMEOUT_SECONDS)["id"]
    except RAZORPAY_ERRORS as error:
        raise connection_problem(error) from error


def get_razorpay_payments(razorpay_order_id):
    """Return every payment attempt for this Razorpay order."""
    client = get_client()
    try:
        return client.order.payments(razorpay_order_id, timeout=TIMEOUT_SECONDS)["items"]
    except RAZORPAY_ERRORS as error:
        raise connection_problem(error) from error


def is_signature_correct(razorpay_order_id, razorpay_payment_id, signature):
    """Only Razorpay and our server know the secret, so nobody else can make this signature."""
    client = get_client()
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": signature,
        })
    except SignatureVerificationError:
        return False
    return True


def connection_problem(error):
    """Write the real reason in the server log, and give the customer a simple message."""
    current_app.logger.error("Razorpay problem: %s: %s", type(error).__name__, error)
    return PaymentError(
        "We could not reach the payment service. Your order is safe. Please try again.", 502
    )
