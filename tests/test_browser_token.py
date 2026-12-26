"""Tests for the token and the "View your last order" link in a real browser."""

import pytest
from playwright.sync_api import expect

from app.db import get_db
from app.tokens import today_in_india
from test_browser import DOSA, add_and_open_cart, assert_fits_phone
from test_browser_payment import finish_payment, open_window

LAST_ORDER = "#last-order"


def confirm_order(page):
    add_and_open_cart(page, DOSA)
    page.check('input[value="takeaway"]')
    page.click("#confirm-button")
    page.wait_for_url("**/orders/*")
    return page.url


@pytest.mark.parametrize("last_number, expected", [(0, "1"), (1233, "1234")])
def test_token_is_shown_after_paying(app, page, fake_razorpay, last_number, expected):  # AC1, AC4, AC12
    confirm_order(page)
    expect(page.locator(".token-number")).to_have_count(0)
    if last_number:
        with app.app_context():
            order = get_db().execute(
                "INSERT INTO orders (public_id, checkout_key, order_type, total_paise)"
                " VALUES ('other', 'other', 'takeaway', 100)"
            ).lastrowid
            get_db().execute(
                "INSERT INTO tokens (order_id, token_date, token_number) VALUES (?, ?, ?)",
                (order, today_in_india(), last_number),
            )
            get_db().commit()
    page.wait_for_function("Boolean(window.Razorpay)")
    finish_payment(page, fake_razorpay.pay(open_window(page), 8000))
    expect(page.locator(".token-number")).to_have_text(expected)
    assert_fits_phone(page)
    page.reload()
    expect(page.locator(".token-number")).to_have_text(expected)


def test_menu_links_to_the_latest_order(page):  # AC13
    page.goto("/")
    expect(page.locator(LAST_ORDER)).to_be_hidden()
    first = confirm_order(page)
    page.goto("/")
    assert_fits_phone(page)
    page.click(LAST_ORDER)
    page.wait_for_url(first)
    second = confirm_order(page)
    assert second != first
    page.goto("/")
    page.click(LAST_ORDER)
    page.wait_for_url(second)


@pytest.mark.parametrize("saved", ["javascript:alert(1)", "https://example.com/orders/a", "/orders/", ""])
def test_damaged_link_is_not_shown(page, saved):  # AC13
    page.goto("/")
    page.evaluate("saved => localStorage.setItem('lastOrder', saved)", saved)
    page.reload()
    expect(page.locator(LAST_ORDER)).to_be_hidden()
