"""Tests for app/razorpay_api.py. The internet connection is replaced, so Razorpay is never called."""

import json

import pytest
import requests

from app import razorpay_api
from app.razorpay_api import (
    PaymentError, create_razorpay_order, get_client, get_razorpay_payments, is_signature_correct,
)
from conftest import SECRET, sign


@pytest.fixture
def internet(monkeypatch):
    """Records each request, and gives the answer set by the test."""
    class Internet:
        status = 200
        body = {}
        error = None
        calls = []

        def answer(self, session, url, **options):
            self.calls.append((url, options))
            if self.error:
                raise self.error
            response = requests.Response()
            response.status_code = self.status
            response._content = self.body if isinstance(self.body, bytes) else json.dumps(self.body).encode()
            return response

    fake = Internet()
    fake.calls = []
    monkeypatch.setattr(requests.Session, "post", lambda *a, **k: fake.answer(*a, **k))
    monkeypatch.setattr(requests.Session, "get", lambda *a, **k: fake.answer(*a, **k))
    return fake


# --- get_client ---

def test_get_client_uses_the_test_keys(app):
    with app.app_context():
        assert get_client().auth == ("rzp_test_fake", SECRET)


@pytest.mark.parametrize("key_id, secret", [
    ("", ""), ("rzp_test_fake", ""), ("", "secret"), ("rzp_live_real", "secret"),
])
def test_get_client_refuses_missing_or_live_keys(app, key_id, secret):  # AC10
    app.config.update(RAZORPAY_KEY_ID=key_id, RAZORPAY_KEY_SECRET=secret)
    with app.app_context(), pytest.raises(PaymentError) as error:
        get_client()
    assert error.value.status == 503


# --- create_razorpay_order ---

def test_create_order_sends_the_amount_and_returns_the_id(app, internet):  # AC2
    internet.body = {"id": "order_1"}
    with app.app_context():
        assert create_razorpay_order(19000, "abc") == "order_1"
    url, options = internet.calls[0]
    sent = json.loads(options["data"])
    assert url == "https://api.razorpay.com/v1/orders"
    assert (sent["amount"], sent["currency"], sent["receipt"]) == (19000, "INR", "abc")
    assert sent["payment"]["capture"] == "automatic"
    assert options["timeout"] == 10
    assert options["auth"] == ("rzp_test_fake", SECRET)


# --- get_razorpay_payments ---

def test_get_payments_returns_the_list(app, internet):
    internet.body = {"items": [{"id": "pay_1"}]}
    with app.app_context():
        assert get_razorpay_payments("order_1") == [{"id": "pay_1"}]
    assert internet.calls[0][0] == "https://api.razorpay.com/v1/orders/order_1/payments"


# --- Razorpay problems (connection_problem) ---

@pytest.mark.parametrize("action", [
    lambda: create_razorpay_order(100, "abc"), lambda: get_razorpay_payments("order_1"),
])
@pytest.mark.parametrize("changes", [
    {"error": requests.ConnectionError("no internet")},
    {"error": requests.Timeout("too slow")},
    {"status": 401, "body": {"error": {"code": "BAD_REQUEST_ERROR", "description": "Authentication failed"}}},
    {"status": 500, "body": {"error": {"code": "SERVER_ERROR", "description": "down"}}},
    {"status": 502, "body": b"<html>Bad gateway</html>"},
])
def test_razorpay_problem_gives_a_clear_message(app, internet, action, changes):  # AC9
    for name, value in changes.items():
        setattr(internet, name, value)
    with app.app_context(), pytest.raises(PaymentError) as error:
        action()
    assert error.value.status == 502
    assert "Your order is safe" in error.value.message


# --- is_signature_correct ---

def test_correct_signature(app):
    with app.app_context():
        assert is_signature_correct("order_1", "pay_1", sign("order_1", "pay_1"))


@pytest.mark.parametrize("signature", [
    "", "0" * 64,
    sign("order_2", "pay_1"),                    # made for another order
    sign("order_1", "pay_2"),                    # made for another payment
    sign("order_1", "pay_1", "another-secret"),  # made by someone without our secret
])
def test_wrong_signature(app, signature):  # AC4
    with app.app_context():
        assert not is_signature_correct("order_1", "pay_1", signature)
