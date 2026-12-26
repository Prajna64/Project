"""Tests for app/routes/payments.py, using a fake Razorpay (see conftest.py).
The sample order is 2 Masala Dosa and 1 Filter Coffee = ₹190 = 19000 paise."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import razorpay_api
from app.db import get_db
from app.razorpay_api import PaymentError
from app.routes.payments import mark_as_paid
from conftest import SECRET, sign

pytestmark = pytest.mark.usefixtures("fake_razorpay")


def run_sql(app, sql):
    with app.app_context():
        rows = get_db().execute(sql).fetchall()
        get_db().commit()
        return rows


def new_order(app, key="a" * 32):
    """Save an order and return the address of its page."""
    response = app.test_client().post("/api/orders", json={
        "items": [{"id": 7, "quantity": 2}, {"id": 10, "quantity": 1}],
        "order_type": "eat_here", "checkout_key": key,
    })
    return response.json["order_url"]


def send(app, order_url, action="", data=None):
    """Call the payment API. action is "", "/verify" or "/check"."""
    return app.test_client().post(f"/api{order_url}/payment{action}", json=data or {})


def start(app, order_url):
    return send(app, order_url).json["razorpay_order_id"]


def order_status(app):
    return run_sql(app, "SELECT status FROM orders")[0]["status"]


def make_old(app):
    run_sql(app, "UPDATE orders SET created_at = datetime('now', '-31 minutes')")


@pytest.fixture
def order_url(app):
    return new_order(app)


# --- start_payment ---

def test_start_uses_the_saved_total(app, order_url, fake_razorpay):  # AC2
    response = send(app, order_url, data={"amount": 100, "total_paise": 100})
    assert response.status_code == 200
    assert response.json["amount"] == 19000
    assert response.json["key_id"] == "rzp_test_fake"
    assert [amount for amount, _ in fake_razorpay.created] == [19000]
    assert order_status(app) == "pending_payment"


def test_start_again_uses_the_same_razorpay_order(app, order_url, fake_razorpay):  # AC7
    assert start(app, order_url) == start(app, order_url)
    assert len(fake_razorpay.created) == 1


def test_many_taps_together_use_one_razorpay_order(app, order_url):  # AC7
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: send(app, order_url), range(8)))
    assert {r.status_code for r in responses} == {200}
    assert len({r.json["razorpay_order_id"] for r in responses}) == 1
    assert run_sql(app, "SELECT COUNT(*) FROM payments")[0][0] == 1


def test_start_is_refused_when_already_paid(app, order_url, fake_razorpay):
    fake_razorpay.pay(start(app, order_url), 19000)  # paid, but the phone never told us
    response = send(app, order_url)
    assert (response.status_code, response.json["status"]) == (409, "paid")
    assert order_status(app) == "paid"


def test_start_is_refused_while_a_payment_is_processing(app, order_url, fake_razorpay):
    fake_razorpay.pay(start(app, order_url), 19000, status="authorized")
    response = send(app, order_url)
    assert (response.status_code, response.json["status"]) == (409, "processing")


def test_start_works_again_after_a_failed_payment(app, order_url, fake_razorpay):  # AC6
    razorpay_order_id = start(app, order_url)
    fake_razorpay.pay(razorpay_order_id, 19000, status="failed")
    assert start(app, order_url) == razorpay_order_id


def test_sold_out_item_stops_the_payment(app, order_url, fake_razorpay):  # AC14
    run_sql(app, "UPDATE menu_items SET is_available = 0 WHERE id = 7")
    response = send(app, order_url)
    assert response.status_code == 409
    assert "Masala Dosa" in response.json["message"]
    assert "Filter Coffee" not in response.json["message"]
    assert fake_razorpay.created == []


def test_old_order_cannot_be_paid(app, order_url, fake_razorpay):  # AC15
    make_old(app)
    response = send(app, order_url)
    assert response.status_code == 409
    assert "30 minutes" in response.json["message"]
    assert fake_razorpay.created == []


def test_order_just_inside_the_time_limit_can_be_paid(app, order_url):  # AC15
    run_sql(app, "UPDATE orders SET created_at = datetime('now', '-29 minutes')")
    assert send(app, order_url).status_code == 200


def test_missing_keys_stop_only_the_payment(app, order_url, monkeypatch):  # AC10
    monkeypatch.undo()  # use the real create_razorpay_order, which checks the keys first
    app.config["RAZORPAY_KEY_ID"] = ""
    response = send(app, order_url)
    assert response.status_code == 503
    assert "ask at the counter" in response.json["message"]
    for url in ("/", "/cart", order_url):
        assert app.test_client().get(url).status_code == 200


# --- verify_payment ---

def test_verified_payment_marks_the_order_paid(app, order_url, fake_razorpay):  # AC3
    result = fake_razorpay.pay(start(app, order_url), 19000)
    response = send(app, order_url, "/verify", result)
    assert (response.status_code, response.json) == (200, {"status": "paid"})
    assert order_status(app) == "paid"
    payment = run_sql(app, "SELECT * FROM payments")[0]
    assert payment["razorpay_payment_id"] == result["razorpay_payment_id"]
    assert payment["paid_at"]


def test_verify_twice_changes_nothing(app, order_url, fake_razorpay):  # AC7
    result = fake_razorpay.pay(start(app, order_url), 19000)
    send(app, order_url, "/verify", result)
    before = tuple(run_sql(app, "SELECT * FROM payments")[0])
    assert send(app, order_url, "/verify", result).status_code == 200
    assert tuple(run_sql(app, "SELECT * FROM payments")[0]) == before


@pytest.mark.parametrize("changes", [
    {"razorpay_signature": "0" * 64},
    {"razorpay_signature": "é" * 64},
    {"razorpay_signature": None},
    {"razorpay_payment_id": "pay_another"},
    {"razorpay_payment_id": 5},
    {"razorpay_order_id": "order_another"},
])
def test_fake_payment_is_refused(app, order_url, fake_razorpay, changes):  # AC4
    result = fake_razorpay.pay(start(app, order_url), 19000)
    response = send(app, order_url, "/verify", {**result, **changes})
    assert response.status_code == 400
    assert order_status(app) == "pending_payment"


def test_verify_needs_data_and_a_started_payment(app, order_url):  # AC4
    data = {"razorpay_order_id": "order_1", "razorpay_payment_id": "pay_1",
            "razorpay_signature": sign("order_1", "pay_1")}
    assert send(app, order_url, "/verify", data).status_code == 400  # Pay was never tapped
    start(app, order_url)
    response = app.test_client().post(f"/api{order_url}/payment/verify", data="not json")
    assert response.status_code == 400


def test_payment_of_another_order_is_refused(app, fake_razorpay):  # AC5
    first, second = new_order(app), new_order(app, key="b" * 32)
    start(app, second)
    result = fake_razorpay.pay(start(app, first), 19000)
    assert send(app, second, "/verify", result).status_code == 400
    assert {row["status"] for row in run_sql(app, "SELECT status FROM orders")} == {"pending_payment"}


@pytest.mark.parametrize("changes", [
    {"amount": 100}, {"currency": "USD"}, {"order_id": "order_another"},
    {"status": "authorized"}, {"status": "created"},
])
def test_correct_signature_is_not_enough(app, order_url, fake_razorpay, changes):  # AC5
    """The phone's message is genuine, but Razorpay does not have our full amount."""
    result = fake_razorpay.pay(start(app, order_url), **{"amount": 19000, **changes})
    response = send(app, order_url, "/verify", result)
    assert response.json == {"status": "processing"}
    assert order_status(app) == "pending_payment"


# --- check_payment ---

def test_check_finds_a_payment_the_phone_never_reported(app, order_url, fake_razorpay):  # AC8
    fake_razorpay.pay(start(app, order_url), 19000)
    assert send(app, order_url, "/check").json == {"status": "paid"}
    assert order_status(app) == "paid"


def test_check_finds_success_after_a_failed_attempt(app, order_url, fake_razorpay):  # AC6
    razorpay_order_id = start(app, order_url)
    fake_razorpay.pay(razorpay_order_id, 19000, status="failed")
    fake_razorpay.pay(razorpay_order_id, 19000)
    assert send(app, order_url, "/check").json == {"status": "paid"}


def test_check_before_paying(app, order_url):
    assert send(app, order_url, "/check").json == {"status": "pending_payment"}  # not started
    start(app, order_url)
    assert send(app, order_url, "/check").json == {"status": "pending_payment"}  # started only


@pytest.mark.parametrize("status, expected", [
    ("created", "pending_payment"), ("failed", "pending_payment"),
    ("refunded", "pending_payment"), ("authorized", "processing"),
])
def test_only_a_captured_payment_counts(app, order_url, fake_razorpay, status, expected):  # AC5
    fake_razorpay.pay(start(app, order_url), 19000, status=status)
    assert send(app, order_url, "/check").json == {"status": expected}
    assert order_status(app) == "pending_payment"


def test_payment_already_made_is_accepted_late(app, order_url, fake_razorpay):  # AC15
    fake_razorpay.pay(start(app, order_url), 19000)
    make_old(app)
    run_sql(app, "UPDATE menu_items SET is_available = 0 WHERE id = 7")
    assert send(app, order_url, "/check").json == {"status": "paid"}


# --- Problems for every address ---

@pytest.mark.parametrize("action", ["", "/verify", "/check"])
def test_wrong_order_link(app, fake_razorpay, action):  # AC12
    assert send(app, "/orders/wrong", action).status_code == 404
    assert fake_razorpay.created == []


def test_razorpay_failure_leaves_the_order_safe(app, order_url, fake_razorpay, monkeypatch):  # AC9
    def fail(*args):
        raise PaymentError("Your order is safe.", 502)

    result = fake_razorpay.pay(start(app, order_url), 19000)
    monkeypatch.setattr(razorpay_api, "get_razorpay_payments", fail)
    for action in ("", "/verify", "/check"):
        assert send(app, order_url, action, result).status_code == 502
    assert order_status(app) == "pending_payment"
    monkeypatch.setattr(razorpay_api, "get_razorpay_payments", fake_razorpay.get_payments)
    assert send(app, order_url, "/check").json == {"status": "paid"}  # found later


# --- mark_as_paid ---

def test_nothing_is_saved_when_saving_fails_halfway(app, order_url):
    start(app, order_url)
    run_sql(app, "CREATE TRIGGER fail BEFORE UPDATE ON orders"
                 " BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with app.app_context(), pytest.raises(sqlite3.IntegrityError):
        mark_as_paid(1, "pay_1")
    assert run_sql(app, "SELECT paid_at FROM payments")[0]["paid_at"] is None


# --- Order page ---

def test_order_page_before_and_after_payment(app, order_url, fake_razorpay):  # AC1
    page = app.test_client().get(order_url).text
    assert "Pay ₹190" in page and 'data-started="no"' in page
    fake_razorpay.pay(start(app, order_url), 19000)
    assert 'data-started="yes"' in app.test_client().get(order_url).text
    send(app, order_url, "/check")
    page = app.test_client().get(order_url).text
    assert "<strong>Paid</strong>" in page
    assert "pay-button" not in page and "checkout.js" not in page


def test_secret_is_never_sent_to_the_phone(app, order_url, fake_razorpay):  # AC11
    client = app.test_client()
    texts = [client.get(url).text for url in ("/", "/cart", order_url)]
    texts.append(send(app, order_url).text)
    result = fake_razorpay.pay(start(app, order_url), 19000)
    texts += [send(app, order_url, action, result).text for action in ("/verify", "/check")]
    texts.append(client.get(order_url).text)
    assert all(SECRET not in text for text in texts)
