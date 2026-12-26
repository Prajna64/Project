"""Tests for app/tokens.py and for creating a token when an order is paid (fake Razorpay)."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pytest

from app import tokens
from app.db import get_db
from app.routes.payments import mark_as_paid
from app.tokens import create_token, get_token_number, today_in_india
from test_payments import new_order, order_status, run_sql, send, start

TOTAL = 19000  # the total of the sample order in test_payments.py


def all_tokens(app):
    """Return (order id, date, number) of every token, oldest first."""
    rows = run_sql(app, "SELECT order_id, token_date, token_number FROM tokens ORDER BY id")
    return [tuple(row) for row in rows]


def token_numbers(app):
    return [number for _, _, number in all_tokens(app)]


def new_orders(app, count):
    return [new_order(app, key=f"{number:032d}") for number in range(count)]


def pay(app, fake_razorpay, order_url):
    """Pay for an order and return the reply of our server."""
    return send(app, order_url, "/verify", fake_razorpay.pay(start(app, order_url), TOTAL))


@pytest.fixture
def order_url(app, fake_razorpay):
    return new_order(app)


# --- today_in_india ---

@pytest.mark.parametrize("utc_time, expected", [
    (datetime(2026, 12, 26, 18, 29, 59, tzinfo=timezone.utc), "2026-12-26"),  # 11:59:59 pm in India
    (datetime(2026, 12, 26, 18, 30, 0, tzinfo=timezone.utc), "2026-12-27"),   # midnight in India
])
def test_date_changes_at_midnight_in_india(monkeypatch, utc_time, expected):  # AC9
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return utc_time.astimezone(tz)

    monkeypatch.setattr(tokens, "datetime", FixedClock)
    assert today_in_india() == expected


# --- create_token and get_token_number ---

def test_order_without_a_token(app, order_url):
    with app.app_context():
        assert get_token_number(1) is None
        assert get_token_number(999) is None


def test_create_token_again_keeps_the_first_one(app, order_url):  # AC4
    with app.app_context(), get_db():
        create_token(1)
        create_token(1)
        assert get_token_number(1) == 1
    assert token_numbers(app) == [1]


def test_token_needs_a_real_order(app):
    with app.app_context(), pytest.raises(sqlite3.IntegrityError):
        create_token(999)


def test_numbers_start_again_each_day(app, fake_razorpay, monkeypatch):  # AC9
    first, second, third = new_orders(app, 3)
    monkeypatch.setattr(tokens, "today_in_india", lambda: "2026-12-26")
    pay(app, fake_razorpay, first)
    pay(app, fake_razorpay, second)
    monkeypatch.setattr(tokens, "today_in_india", lambda: "2026-12-27")
    pay(app, fake_razorpay, third)
    with app.app_context():
        mark_as_paid(1, "pay_again")  # yesterday's order keeps its token
    assert all_tokens(app) == [(1, "2026-12-26", 1), (2, "2026-12-26", 2), (3, "2026-12-27", 1)]


def test_database_refuses_the_same_number_twice_in_a_day(app, fake_razorpay):
    new_orders(app, 2)
    insert = "INSERT INTO tokens (order_id, token_date, token_number) VALUES ({}, '2026-12-26', 5)"
    run_sql(app, insert.format(1))
    with pytest.raises(sqlite3.IntegrityError):
        run_sql(app, insert.format(2))


# --- Only a verified payment gives a token ---

def test_verified_payment_gives_a_token(app, order_url, fake_razorpay):  # AC1
    assert pay(app, fake_razorpay, order_url).json == {"status": "paid"}
    assert all_tokens(app) == [(1, today_in_india(), 1)]


def test_payment_found_later_gives_a_token(app, order_url, fake_razorpay):  # AC10
    fake_razorpay.pay(start(app, order_url), TOTAL)
    assert send(app, order_url, "/check").json == {"status": "paid"}
    assert token_numbers(app) == [1]


@pytest.mark.parametrize("changes", [
    {"status": "failed"}, {"status": "authorized"},             # AC2
    {"amount": 100}, {"currency": "USD"}, {"order_id": "order_another"},  # AC3
])
def test_no_token_without_the_full_payment(app, order_url, fake_razorpay, changes):
    result = fake_razorpay.pay(start(app, order_url), **{"amount": TOTAL, **changes})
    send(app, order_url, "/verify", result)
    send(app, order_url, "/check")
    assert all_tokens(app) == []


def test_no_token_for_a_wrong_signature(app, order_url, fake_razorpay):  # AC3
    result = fake_razorpay.pay(start(app, order_url), TOTAL)
    response = send(app, order_url, "/verify", {**result, "razorpay_signature": "0" * 64})
    assert response.status_code == 400
    assert all_tokens(app) == []


def test_no_token_for_the_payment_of_another_order(app, fake_razorpay):  # AC3
    first, second = new_orders(app, 2)
    start(app, second)
    result = fake_razorpay.pay(start(app, first), TOTAL)
    assert send(app, second, "/verify", result).status_code == 400
    assert all_tokens(app) == []


# --- One token per order, one order per token ---

def test_repeating_everything_keeps_the_same_token(app, order_url, fake_razorpay):  # AC4
    result = fake_razorpay.pay(start(app, order_url), TOTAL)
    for action in ("/verify", "/verify", "/check", ""):
        send(app, order_url, action, result)
        app.test_client().get(order_url)
    assert token_numbers(app) == [1]


def test_confirmations_at_the_same_moment_give_one_token(app, order_url, fake_razorpay):  # AC5
    result = fake_razorpay.pay(start(app, order_url), TOTAL)
    with ThreadPoolExecutor(8) as pool:
        replies = list(pool.map(lambda _: send(app, order_url, "/verify", result).json, range(8)))
    assert replies == [{"status": "paid"}] * 8
    assert token_numbers(app) == [1]


def test_orders_paid_at_the_same_moment_get_different_tokens(app, fake_razorpay):  # AC6
    urls = new_orders(app, 8)
    results = [fake_razorpay.pay(start(app, url), TOTAL) for url in urls]
    with ThreadPoolExecutor(8) as pool:
        replies = list(pool.map(lambda url, result: send(app, url, "/verify", result).json, urls, results))
    assert replies == [{"status": "paid"}] * 8
    assert token_numbers(app) == [1, 2, 3, 4, 5, 6, 7, 8]
    assert len({order_id for order_id, _, _ in all_tokens(app)}) == 8


def test_tokens_follow_the_order_of_payment(app, fake_razorpay):  # AC7
    first, unpaid, third = new_orders(app, 3)
    pay(app, fake_razorpay, third)
    start(app, unpaid)
    pay(app, fake_razorpay, first)
    assert [(order_id, number) for order_id, _, number in all_tokens(app)] == [(3, 1), (1, 2)]


def test_order_is_not_paid_if_the_token_cannot_be_saved(app, order_url, fake_razorpay):  # AC8
    fake_razorpay.pay(start(app, order_url), TOTAL)
    run_sql(app, "CREATE TRIGGER fail BEFORE INSERT ON tokens"
                 " BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        send(app, order_url, "/check")
    assert order_status(app) == "pending_payment"
    assert run_sql(app, "SELECT paid_at FROM payments")[0]["paid_at"] is None

    run_sql(app, "DROP TRIGGER fail")
    assert send(app, order_url, "/check").json == {"status": "paid"}
    assert token_numbers(app) == [1]


def test_token_sent_by_the_phone_is_ignored(app, order_url, fake_razorpay):  # AC11
    result = fake_razorpay.pay(start(app, order_url), TOTAL)
    send(app, order_url, "/verify", {**result, "token_number": 99, "token": 99})
    assert token_numbers(app) == [1]


# --- Order page ---

def test_order_page_shows_the_token_only_after_payment(app, order_url, fake_razorpay):  # AC1, AC2
    client = app.test_client()
    assert "Your token number" not in client.get(order_url).text
    pay(app, fake_razorpay, order_url)
    page = client.get(order_url).text
    assert '<p class="token-number">1</p>' in page
    assert "not ready yet" not in page


def test_token_number_does_not_open_an_order(app, order_url, fake_razorpay):
    pay(app, fake_razorpay, order_url)
    assert app.test_client().get("/orders/1").status_code == 404
