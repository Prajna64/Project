"""Tests for app/kitchen.py and app/routes/kitchen.py: login, the list and moving orders."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import tokens
from app.kitchen import format_time, get_kitchen_status, is_one_step, move_order
from conftest import KITCHEN_PASSWORD
from test_payments import new_order, run_sql, send, start
from test_tokens import TOTAL, new_orders, pay

LIST = "/api/kitchen/orders"


def log_in(app, password=KITCHEN_PASSWORD):
    client = app.test_client()
    client.post("/kitchen/login", data={"password": password})
    return client


def move(client, order_id, from_status, to_status):
    return client.post(f"{LIST}/{order_id}/status", json={"from": from_status, "to": to_status})


def listed(client, group="orders"):
    """Return (token, status) of each order in the list."""
    return [(order["token"], order["status"]) for order in client.get(LIST).json[group]]


@pytest.fixture
def staff(app):
    return log_in(app)


@pytest.fixture
def paid_url(app, fake_razorpay):
    """The page of one paid order, with id 1 and token 1."""
    order_url = new_order(app)
    pay(app, fake_razorpay, order_url)
    return order_url


# --- Login ---

def test_correct_password_opens_the_dashboard(app):  # AC10
    client = app.test_client()
    assert client.get("/kitchen/login").status_code == 200
    response = client.post("/kitchen/login", data={"password": KITCHEN_PASSWORD})
    assert response.location == "/kitchen"
    assert "HttpOnly" in response.headers["Set-Cookie"]
    assert "SameSite=Strict" in response.headers["Set-Cookie"]
    page = client.get("/kitchen")
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("data", [
    {}, {"password": ""}, {"password": "wrong"}, {"password": "पासवर्ड"},
    {"password": KITCHEN_PASSWORD.upper()}, {"password": KITCHEN_PASSWORD + " "},
])
def test_wrong_password_is_refused(app, data):  # AC11
    client = app.test_client()
    response = client.post("/kitchen/login", data=data)
    assert response.status_code == 401
    assert "Wrong password." in response.text
    assert client.get(LIST).status_code == 401


@pytest.mark.parametrize("missing", ["KITCHEN_PASSWORD", "SECRET_KEY"])
def test_dashboard_is_closed_when_not_set_up(app, missing):  # AC11
    app.config[missing] = ""
    client = app.test_client()
    for password in ("", KITCHEN_PASSWORD):
        response = client.post("/kitchen/login", data={"password": password})
        assert response.status_code == 503
        assert "not set up yet" in response.text
    assert client.get("/kitchen").location == "/kitchen/login"
    assert client.get(LIST).status_code == 401
    assert client.get("/").status_code == 200  # customers can still order


def test_nothing_works_without_login(app, paid_url):  # AC10
    client = app.test_client()
    client.set_cookie("session", "fake.cookie.value")
    assert client.get("/kitchen").location == "/kitchen/login"
    assert client.get(LIST).status_code == 401
    assert move(client, 1, "new", "preparing").status_code == 401
    assert listed(log_in(app)) == [(1, "new")]


def test_logout_closes_the_dashboard(staff):  # AC10
    assert staff.post("/kitchen/logout").location == "/kitchen/login"
    assert staff.get("/kitchen").location == "/kitchen/login"
    assert staff.get(LIST).status_code == 401


# --- The list ---

def test_list_shows_what_the_kitchen_needs(app, staff, paid_url):  # AC1
    run_sql(app, "UPDATE payments SET paid_at = '2026-12-26 13:35:00'")
    assert staff.get(LIST).json == {
        "orders": [{
            "id": 1, "token": 1, "status": "new", "order_type": "Eat here", "paid_at": "7:05 PM",
            "items": [{"name": "Masala Dosa", "quantity": 2}, {"name": "Filter Coffee", "quantity": 1}],
        }],
        "collected": [],
    }


def test_empty_list(staff):  # AC14
    assert staff.get(LIST).json == {"orders": [], "collected": []}


@pytest.mark.parametrize("payment_status", ["failed", "authorized"])
def test_unpaid_orders_are_not_listed(app, staff, fake_razorpay, payment_status):  # AC2, AC6
    order_url = new_order(app)
    fake_razorpay.pay(start(app, order_url), TOTAL, status=payment_status)
    send(app, order_url, "/check")
    assert listed(staff) == []
    assert move(staff, 1, "new", "preparing").status_code == 404
    assert run_sql(app, "SELECT * FROM kitchen_orders") == []


def test_orders_are_in_token_order(app, staff, fake_razorpay):  # AC3
    first, second, third = new_orders(app, 3)
    for order_url in (third, first, second):
        pay(app, fake_razorpay, order_url)
    orders = staff.get(LIST).json["orders"]
    assert [(order["token"], order["id"]) for order in orders] == [(1, 3), (2, 1), (3, 2)]


def test_yesterdays_orders_leave_the_list(app, staff, paid_url, monkeypatch):  # AC15
    move(staff, 1, "new", "preparing")
    monkeypatch.setattr(tokens, "today_in_india", lambda: "2099-01-01")
    assert listed(staff) == []
    assert move(staff, 1, "preparing", "ready").status_code == 404
    with app.app_context():
        assert get_kitchen_status(1) == "preparing"  # still saved


def test_only_the_last_10_collected_orders_are_listed(app, staff, fake_razorpay):  # AC8
    for number, order_url in enumerate(new_orders(app, 12), start=1):
        pay(app, fake_razorpay, order_url)
        run_sql(app, "INSERT INTO kitchen_orders (order_id, status, updated_at)"
                     f" VALUES ({number}, 'collected', '2026-12-26 10:00:{number:02d}')")
    assert listed(staff) == []
    assert [token for token, _ in listed(staff, "collected")] == list(range(12, 2, -1))


# --- Moving an order ---

def test_order_moves_through_every_step_and_back(app, staff, paid_url):  # AC5, AC8, AC9
    steps = ["new", "preparing", "ready", "collected"]
    for now, following in zip(steps, steps[1:]):
        assert move(staff, 1, now, following).json == {"status": following}
        group = "collected" if following == "collected" else "orders"
        assert listed(staff, group) == [(1, following)]
    assert listed(staff) == []
    for now, before in zip(steps[::-1], steps[-2::-1]):
        assert move(staff, 1, now, before).json == {"status": before}
        assert listed(staff) == [(1, before)]


@pytest.mark.parametrize("data", [
    {"from": "new", "to": "ready"}, {"from": "new", "to": "collected"}, {"from": "new", "to": "new"},
    {"from": "collected", "to": "new"}, {"from": "new", "to": "paid"}, {"from": "new"}, {},
    {"from": ["new"], "to": {"a": 1}}, {"from": None, "to": None}, [], "text", None,
])
def test_wrong_changes_are_refused(staff, paid_url, data):  # AC6
    assert staff.post(f"{LIST}/1/status", json=data).status_code == 400
    assert listed(staff) == [(1, "new")]


def test_unknown_order_is_refused(app, staff):  # AC6
    assert move(staff, 999, "new", "preparing").status_code == 404
    assert run_sql(app, "SELECT * FROM kitchen_orders") == []


def test_second_tap_changes_nothing(staff, paid_url):  # AC7
    assert move(staff, 1, "new", "preparing").status_code == 200
    assert move(staff, 1, "new", "preparing").status_code == 409
    assert listed(staff) == [(1, "preparing")]


def test_many_screens_tapping_together_move_it_once(app, staff, paid_url):  # AC7
    clients = [log_in(app) for _ in range(8)]
    with ThreadPoolExecutor(8) as pool:
        replies = list(pool.map(lambda client: move(client, 1, "new", "preparing").status_code, clients))
    assert sorted(replies) == [200] + [409] * 7
    assert listed(staff) == [(1, "preparing")]


def test_moving_does_not_change_the_order_or_payment(app, staff, paid_url):
    tables = ["orders", "order_items", "payments", "tokens"]
    before = [[tuple(row) for row in run_sql(app, f"SELECT * FROM {table}")] for table in tables]
    move(staff, 1, "new", "preparing")
    after = [[tuple(row) for row in run_sql(app, f"SELECT * FROM {table}")] for table in tables]
    assert after == before


# --- The customer's order page ---

def test_customer_sees_each_step(app, staff, paid_url):  # AC12
    client = app.test_client()
    messages = {"new": "Order received", "preparing": "Preparing your food",
                "ready": "Ready. Please collect it at the counter.", "collected": "Collected"}
    steps = list(messages)
    for number, step in enumerate(steps):
        if number:
            move(staff, 1, steps[number - 1], step)
        assert client.get(f"/api{paid_url}/status").json == {"status": step, "message": messages[step]}
        assert messages[step] in client.get(paid_url).text


def test_no_step_for_unpaid_or_unknown_orders(app, fake_razorpay):  # AC12
    client = app.test_client()
    order_url = new_order(app)
    assert client.get(f"/api{order_url}/status").status_code == 404
    assert client.get("/api/orders/wrong/status").status_code == 404
    assert "kitchen-status" not in client.get(order_url).text


# --- Small functions ---

@pytest.mark.parametrize("utc_text, expected", [
    ("2026-12-26 13:35:00", "7:05 PM"), ("2026-12-26 18:30:00", "12:00 AM"),
    ("2026-12-26 06:30:00", "12:00 PM"), ("2026-12-26 04:40:59", "10:10 AM"),
])
def test_format_time(utc_text, expected):
    assert format_time(utc_text) == expected


def test_is_one_step():
    assert is_one_step("ready", "collected") and is_one_step("ready", "preparing")
    assert not is_one_step("new", "ready")
    assert not is_one_step("new", "unknown")


def test_move_order_needs_a_real_order_and_the_right_step(app, paid_url):
    with app.app_context():
        assert move_order(1, "ready", "collected") is False
        assert get_kitchen_status(1) == "new"
        with pytest.raises(sqlite3.IntegrityError):
            move_order(999, "new", "preparing")


def test_database_refuses_an_unknown_step(app, paid_url):
    with pytest.raises(sqlite3.IntegrityError):
        run_sql(app, "INSERT INTO kitchen_orders (order_id, status) VALUES (1, 'burnt')")
