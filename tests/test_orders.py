"""Tests for app/routes/orders.py. Sample menu: item 7 = Masala Dosa ₹80, 10 = Filter Coffee ₹30,
12 = Mango Lassi (not available)."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.db import get_db
from app.routes import orders
from app.routes.orders import (
    CartError, find_order_by_key, price_cart, read_json, read_quantities, save_order,
)

KEY = "a" * 32


def order_data(**changes):
    data = {
        "items": [{"id": 7, "quantity": 2}, {"id": 10, "quantity": 1}],
        "order_type": "eat_here",
        "checkout_key": KEY,
    }
    return {**data, **changes}


def send_order(app, **changes):
    return app.test_client().post("/api/orders", json=order_data(**changes))


def run_sql(app, sql):
    """Run one SQL command and return its rows."""
    with app.app_context():
        rows = get_db().execute(sql).fetchall()
        get_db().commit()
        return rows


def count_rows(app):
    """Return (number of orders, number of order items)."""
    return tuple(
        run_sql(app, f"SELECT COUNT(*) FROM {table}")[0][0] for table in ("orders", "order_items")
    )


# --- show_cart ---

def test_cart_page_opens(app):
    response = app.test_client().get("/cart")
    assert response.status_code == 200
    assert "Eat here" in response.text and "Takeaway" in response.text


# --- preview_cart ---

def test_preview_shows_server_prices_and_saves_nothing(app):  # AC4
    response = app.test_client().post("/api/cart", json=order_data())
    assert response.status_code == 200
    assert response.json["total"] == "₹190"
    assert response.json["lines"][0] == {
        "id": 7, "name": "Masala Dosa", "quantity": 2,
        "unit_price": "₹80", "line_total": "₹160", "problem": None,
    }
    assert count_rows(app) == (0, 0)


def test_preview_marks_an_unavailable_item(app):  # AC7
    items = [{"id": 7, "quantity": 1}, {"id": 12, "quantity": 1}]
    response = app.test_client().post("/api/cart", json={"items": items})
    assert response.json["lines"][1]["problem"] == "Not available"
    assert response.json["total"] == "₹80"


def test_preview_explains_an_empty_cart(app):  # AC7
    response = app.test_client().post("/api/cart", json={"items": []})
    assert response.status_code == 400
    assert response.json["message"] == "Your cart is empty."


# --- create_order ---

@pytest.mark.parametrize("order_type, total", [("eat_here", 19000), ("takeaway", 22000)])
def test_order_is_saved_as_pending_payment(app, order_type, total):  # AC5, AC13
    response = send_order(app, order_type=order_type)
    assert response.status_code == 201
    order = run_sql(app, "SELECT * FROM orders")[0]
    assert (order["status"], order["order_type"], order["total_paise"]) == (
        "pending_payment", order_type, total,
    )
    assert response.json["order_url"] == f"/orders/{order['public_id']}"
    items = run_sql(app, "SELECT * FROM order_items ORDER BY id")
    assert [(i["item_name"], i["unit_price_paise"], i["quantity"]) for i in items] == [
        ("Masala Dosa", 8000, 2), ("Filter Coffee", 3000, 1),
    ]


def test_prices_from_the_phone_are_ignored(app):  # AC6
    items = [{"id": 7, "quantity": 1, "unit_price_paise": 1, "price": 1}]
    assert send_order(app, items=items, total_paise=1, status="paid").status_code == 201
    order = run_sql(app, "SELECT * FROM orders")[0]
    assert (order["total_paise"], order["status"]) == (8000, "pending_payment")


@pytest.mark.parametrize("changes", [
    {"items": []},
    {"items": [{"id": 7, "quantity": 11}]},
    {"order_type": None},
    {"order_type": "delivery"},
    {"order_type": ["eat_here"]},
    {"checkout_key": None},
    {"checkout_key": "short"},
    {"checkout_key": "a" * 65},
    {"checkout_key": "a" * 32 + "\n"},
])
def test_wrong_order_data_saves_nothing(app, changes):  # AC7, AC13
    response = send_order(app, **changes)
    assert response.status_code == 400
    assert response.json["message"]
    assert count_rows(app) == (0, 0)


@pytest.mark.parametrize("item_id, name", [(12, "Mango Lassi"), (999, "Unknown item")])
def test_item_that_cannot_be_ordered_stops_the_whole_order(app, item_id, name):  # AC7
    items = [{"id": 7, "quantity": 1}, {"id": item_id, "quantity": 1}]
    response = send_order(app, items=items)
    assert response.status_code == 409
    assert name in response.json["message"]
    assert count_rows(app) == (0, 0)


def test_same_confirmation_twice_creates_one_order(app):  # AC8
    first, second = send_order(app), send_order(app)
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json == second.json
    assert count_rows(app) == (1, 2)


def test_retry_still_works_after_an_item_sells_out(app):  # AC8
    first = send_order(app)
    run_sql(app, "UPDATE menu_items SET is_available = 0 WHERE id = 7")
    assert send_order(app).json == first.json


def test_two_different_carts_create_two_orders(app):
    first, second = send_order(app), send_order(app, checkout_key="b" * 32)
    assert first.json != second.json
    assert count_rows(app) == (2, 4)


# --- show_order ---

def test_order_page_shows_the_order(app):
    page = app.test_client().get(send_order(app).json["order_url"]).text
    for text in ["Pending payment", "Eat here", "Masala Dosa", "2 × ₹80", "₹160", "₹190"]:
        assert text in page


def test_menu_changes_do_not_change_an_old_order(app):  # AC9
    url = send_order(app).json["order_url"]
    before = app.test_client().get(url).text
    run_sql(app, "UPDATE menu_items SET price_paise = 99900, name = 'New name' WHERE id = 7")
    assert app.test_client().get(url).text == before


@pytest.mark.parametrize("link", ["/orders/wrong", "/orders/1"])  # 1 is the internal id
def test_wrong_order_link_shows_not_found(app, link):  # AC10
    send_order(app)
    response = app.test_client().get(link)
    assert response.status_code == 404
    assert "Page not found" in response.text


# --- read_json ---

def test_read_json_returns_the_data(app):
    with app.test_request_context(json={"items": []}):
        assert read_json() == {"items": []}


@pytest.mark.parametrize("body", ["", "not json", "[1, 2]", "null"])
def test_read_json_rejects_wrong_data(app, body):
    with app.test_request_context(method="POST", data=body, content_type="application/json"):
        with pytest.raises(CartError):
            read_json()


# --- read_quantities ---

def test_read_quantities_accepts_1_and_10(app):
    with app.app_context():
        items = [{"id": 7, "quantity": 1}, {"id": 10, "quantity": 10}]
        assert read_quantities({"items": items}) == {7: 1, 10: 10}


@pytest.mark.parametrize("items", [
    None, "text", [], ["text"],
    [{"quantity": 1}], [{"id": "7", "quantity": 1}], [{"id": True, "quantity": 1}],
    [{"id": 7}], [{"id": 7, "quantity": 0}], [{"id": 7, "quantity": -1}],
    [{"id": 7, "quantity": 11}], [{"id": 7, "quantity": 1.5}],
    [{"id": 7, "quantity": "2"}], [{"id": 7, "quantity": True}],
    [{"id": 7, "quantity": 6}, {"id": 7, "quantity": 6}],  # same item twice, to pass the limit
], ids=str)
def test_read_quantities_rejects_wrong_items(app, items):  # AC7
    with app.app_context(), pytest.raises(CartError):
        read_quantities({"items": items})


# --- price_cart ---

def test_price_cart_adds_up_in_paise(app):
    run_sql(app, "UPDATE menu_items SET price_paise = 8050 WHERE id = 7")
    with app.app_context():
        lines, total = price_cart({7: 3, 10: 1})
    assert total == 27150
    assert [line["problem"] for line in lines] == [None, None]


def test_price_cart_does_not_charge_for_problem_items(app):
    with app.app_context():
        lines, total = price_cart({12: 1, 999: 1, 10**30: 1})  # edge: a very large id
    assert total == 0
    assert [line["problem"] for line in lines] == [
        "Not available", "No longer on the menu", "No longer on the menu",
    ]


# --- save_order and find_order_by_key ---

def test_find_order_by_key(app):
    with app.app_context():
        assert find_order_by_key(KEY) is None
        public_id, is_new = save_order({7: 1}, "takeaway", KEY)
        assert is_new
        assert find_order_by_key(KEY) == public_id


def test_nothing_is_saved_when_saving_fails_halfway(app):
    run_sql(app, "CREATE TRIGGER fail BEFORE INSERT ON order_items WHEN NEW.menu_item_id = 10"
                 " BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with app.app_context(), pytest.raises(sqlite3.IntegrityError):
        save_order({7: 1, 10: 1}, "eat_here", KEY)
    assert count_rows(app) == (0, 0)


def test_other_tap_saved_first_returns_its_order(app, monkeypatch):  # AC8
    """The first look finds no order, but another request saves it before we do."""
    with app.app_context():
        first_id, _ = save_order({7: 1}, "eat_here", KEY)
        answers = [None, first_id]
        monkeypatch.setattr(orders, "find_order_by_key", lambda key: answers.pop(0))
        assert save_order({7: 1}, "eat_here", KEY) == (first_id, False)
    assert count_rows(app) == (1, 1)


def test_many_taps_at_the_same_moment_create_one_order(app):  # AC8
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: send_order(app), range(8)))
    assert sorted(r.status_code for r in responses) == [200] * 7 + [201]
    assert len({r.json["order_url"] for r in responses}) == 1
    assert count_rows(app) == (1, 2)
