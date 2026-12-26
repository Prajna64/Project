"""Tests for app/bill.py, and for the takeaway charge and GST in app/routes/orders.py.
The sample order is 2 Masala Dosa and 1 Filter Coffee = 3 pieces = ₹190."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import bill
from app.bill import charge_per_piece, get_bill, half_of_gst, save_bill
from app.db import create_tables
from app.routes.orders import count_pieces, takeaway_label
from test_orders import KEY, order_data, run_sql, send_order
from test_payments import send, start


def open_order(app, order_url):
    return app.test_client().get(order_url).text


def preview(app, **changes):
    return app.test_client().post("/api/cart", json=order_data(**changes))


def make_order_without_bill(app, order_type="takeaway"):
    """An order as it was saved before Feature 6."""
    run_sql(app, "INSERT INTO orders (public_id, checkout_key, order_type, total_paise)"
                 f" VALUES ('old', 'old', '{order_type}', 8000)")
    run_sql(app, "INSERT INTO order_items (order_id, menu_item_id, item_name, unit_price_paise,"
                 " quantity) VALUES (1, 7, 'Masala Dosa', 8000, 1)")


# --- charge_per_piece ---

@pytest.mark.parametrize("order_type, charge", [
    ("takeaway", 1000), ("eat_here", 0), ("", 0), (None, 0), ("delivery", 0), (["takeaway"], 0),
])
def test_only_takeaway_has_a_charge(order_type, charge):  # AC1, AC2
    assert charge_per_piece(order_type) == charge


# --- half_of_gst ---

@pytest.mark.parametrize("total, gst_rate, half", [
    (19000, 500, 452), (22000, 500, 524),  # the examples in requirements.md
    (10500, 500, 250),    # no rounding needed
    (1, 500, 0), (20, 500, 0), (21, 500, 1),  # 21 paise contains exactly 0.5, rounded up
    (22000, 0, 0),        # no GST
    (11800, 1800, 900),   # another rate
])
def test_half_of_gst(total, gst_rate, half):  # AC8
    assert half_of_gst(total, gst_rate) == half


# --- count_pieces and takeaway_label ---

def test_count_pieces_skips_items_that_cannot_be_ordered():  # AC12
    assert count_pieces([]) == 0
    assert count_pieces([
        {"quantity": 2, "problem": None}, {"quantity": 1, "problem": None},
        {"quantity": 5, "problem": "Not available"},
    ]) == 3


def test_takeaway_label():
    assert takeaway_label(3, 1000) == "Takeaway charge (3 × ₹10)"


# --- save_bill and get_bill ---

@pytest.mark.parametrize("total", [1, 99, 8000, 19000, 21999, 22000, 1234567])
def test_the_bill_always_adds_up(app, total):  # AC8
    run_sql(app, "INSERT INTO orders (id, public_id, checkout_key, order_type, total_paise)"
                 f" VALUES (1, 'a', 'a', 'eat_here', {total})")
    with app.app_context():
        save_bill(1, "eat_here", 0, total)
        saved = get_bill({"id": 1, "total_paise": total})
    assert saved["before_gst_paise"] + saved["cgst_paise"] + saved["sgst_paise"] == total


def test_an_order_cannot_have_two_bills(app):
    send_order(app)
    with app.app_context(), pytest.raises(sqlite3.IntegrityError):
        save_bill(1, "takeaway", 3000, 22000)


def test_get_bill_of_an_old_order_is_none(app):  # AC11
    make_order_without_bill(app)
    with app.app_context():
        assert get_bill({"id": 1, "total_paise": 8000}) is None


# --- Cart preview ---

def test_cart_shows_the_takeaway_charge(app):  # AC1
    result = preview(app, order_type="takeaway").json
    assert (result["items_total"], result["takeaway_label"], result["takeaway_charge"],
            result["total"]) == ("₹190", "Takeaway charge (3 × ₹10)", "₹30", "₹220")


@pytest.mark.parametrize("order_type", ["eat_here", "", None, "delivery", ["takeaway"]])
def test_cart_has_no_charge_for_other_choices(app, order_type):  # AC2
    response = preview(app, order_type=order_type)
    assert response.status_code == 200
    assert (response.json["takeaway_label"], response.json["total"]) == ("", "₹190")


def test_unavailable_item_adds_no_charge(app):  # AC12
    items = [{"id": 7, "quantity": 1}, {"id": 12, "quantity": 5}]
    assert preview(app, order_type="takeaway", items=items).json["total"] == "₹90"
    only_unavailable = preview(app, order_type="takeaway", items=items[1:]).json
    assert (only_unavailable["takeaway_label"], only_unavailable["total"]) == ("", "₹0")


# --- Saving the order ---

@pytest.mark.parametrize("order_type, expected", [
    ("takeaway", (1000, 3000, 500, 524, 524, "SAMPLE")),
    ("eat_here", (0, 0, 500, 452, 452, "SAMPLE")),
])
def test_bill_is_saved_with_the_order(app, order_type, expected):  # AC1, AC2
    send_order(app, order_type=order_type)
    assert tuple(run_sql(app, "SELECT * FROM order_bills")[0])[1:] == expected


def test_amounts_from_the_phone_are_ignored(app):  # AC6
    fake = {"takeaway_charge": 0, "takeaway_charge_paise": 0, "charge_per_piece_paise": 0,
            "gst_rate": 0, "cgst_paise": 0, "gstin": "FAKE", "total_paise": 1}
    assert preview(app, order_type="takeaway", **fake).json["total"] == "₹220"
    send_order(app, order_type="takeaway", **fake)
    assert run_sql(app, "SELECT total_paise FROM orders")[0][0] == 22000
    saved = run_sql(app, "SELECT * FROM order_bills")[0]
    assert (saved["takeaway_charge_paise"], saved["gstin"]) == (3000, "SAMPLE")


def test_order_is_not_saved_if_its_bill_fails(app):
    run_sql(app, "CREATE TRIGGER fail BEFORE INSERT ON order_bills"
                 " BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        send_order(app, order_type="takeaway")
    for table in ("orders", "order_items", "order_bills"):
        assert run_sql(app, f"SELECT COUNT(*) FROM {table}")[0][0] == 0


def test_many_taps_create_one_bill(app):  # AC13
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: send_order(app, order_type="takeaway"), range(8)))
    assert [row["total_paise"] for row in run_sql(app, "SELECT * FROM orders")] == [22000]
    assert len(run_sql(app, "SELECT * FROM order_bills")) == 1


def test_razorpay_gets_the_total_with_the_charge(app, fake_razorpay):  # AC5
    order_url = send_order(app, order_type="takeaway").json["order_url"]
    assert "Pay ₹220<" in open_order(app, order_url)
    assert send(app, order_url).json["amount"] == 22000
    assert fake_razorpay.created[0][0] == 22000


def test_paying_without_the_charge_is_not_accepted(app, fake_razorpay):  # AC5
    order_url = send_order(app, order_type="takeaway").json["order_url"]
    result = fake_razorpay.pay(start(app, order_url), 19000)
    assert send(app, order_url, "/verify", result).json["status"] != "paid"


# --- Order page ---

GST_TEXTS = ["Items total", "₹190", "₹220", "Takeaway charge (3 × ₹10)", "₹30",
             "Amount before GST", "₹209.52", "CGST 2.5%", "SGST 2.5%", "₹5.24", "GSTIN",
             "Sample GST details. Not a tax invoice."]


def test_takeaway_bill_before_and_after_payment(app, fake_razorpay):  # AC7, AC9
    order_url = send_order(app, order_type="takeaway").json["order_url"]
    before = open_order(app, order_url)
    result = fake_razorpay.pay(start(app, order_url), 22000)
    assert send(app, order_url, "/verify", result).json["status"] == "paid"
    after = open_order(app, order_url)
    assert "Your token number" in after
    for text in GST_TEXTS:
        assert text in before and text in after


def test_eat_here_bill_has_no_charge_line(app):  # AC2, AC7
    page = open_order(app, send_order(app).json["order_url"])
    assert "Takeaway charge" not in page
    assert "₹180.96" in page and "₹4.52" in page


def test_later_changes_do_not_change_an_old_bill(app, monkeypatch):  # AC10
    order_url = send_order(app, order_type="takeaway").json["order_url"]
    before = open_order(app, order_url)
    monkeypatch.setattr(bill, "TAKEAWAY_CHARGE_PAISE", 2000)
    monkeypatch.setattr(bill, "GST_RATE", 1800)
    monkeypatch.setattr(bill, "GSTIN", "NEW-NUMBER")
    assert open_order(app, order_url) == before
    # A new order uses the new values, and the sample note is gone.
    new_url = send_order(app, order_type="takeaway", checkout_key="b" * 32).json["order_url"]
    new_page = open_order(app, new_url)
    for text in ["₹250", "CGST 9%", "NEW-NUMBER"]:
        assert text in new_page
    assert "Sample GST details" not in new_page


def test_order_from_before_this_feature_still_opens(app):  # AC11
    make_order_without_bill(app)
    page = open_order(app, "/orders/old")
    assert "Pay ₹80<" in page
    for text in ["Items total", "Takeaway charge", "CGST", "GSTIN"]:
        assert text not in page


def test_existing_database_gets_the_new_table(app):  # AC11
    make_order_without_bill(app)
    run_sql(app, "DROP TABLE order_bills")
    with app.app_context():
        create_tables()
    assert run_sql(app, "SELECT total_paise FROM orders")[0][0] == 8000
    assert send_order(app, checkout_key=KEY).status_code == 201
