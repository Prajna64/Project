"""Tests for payment.js in a real browser, with a pretend Razorpay window (see conftest.py)."""

import pytest
from playwright.sync_api import expect

from app.db import get_db

PAY, CHECK, MESSAGE = "#pay-button", "#check-button", "#payment-message"


@pytest.fixture
def order(app, page, fake_razorpay):
    """Open the page of a new ₹80 order."""
    response = app.test_client().post("/api/orders", json={
        "items": [{"id": 7, "quantity": 1}], "order_type": "eat_here", "checkout_key": "a" * 32,
    })
    page.goto(response.json["order_url"])
    page.wait_for_function("Boolean(window.Razorpay)")
    return page


def open_window(page):
    """Tap Pay and return the Razorpay order id given to the payment window."""
    page.click(PAY)
    page.wait_for_function("Boolean(window.razorpayWindow)")
    return page.evaluate("razorpayWindow.options.order_id")


def finish_payment(page, result):
    page.evaluate("result => { razorpayWindow.options.handler(result); }", result)


def close_window(page):
    page.evaluate("() => { razorpayWindow.options.modal.ondismiss(); }")


def expect_paid(page):
    expect(page.locator(".order-status strong")).to_have_text("Paid")
    expect(page.locator(PAY)).to_have_count(0)


def test_successful_payment(order, fake_razorpay):  # AC1, AC3, AC13
    expect(order.locator(PAY)).to_have_text("Pay ₹80")
    assert order.evaluate("document.documentElement.scrollWidth") <= 360
    razorpay_order_id = open_window(order)
    options = order.evaluate("({...razorpayWindow.options, handler: 0, modal: 0})")
    assert (options["key"], options["amount"], options["currency"]) == ("rzp_test_fake", 8000, "INR")
    finish_payment(order, fake_razorpay.pay(razorpay_order_id, 8000))
    expect_paid(order)
    assert order.evaluate("document.documentElement.scrollWidth") <= 360


def test_failed_payment_can_be_tried_again(order, fake_razorpay):  # AC6
    fake_razorpay.pay(open_window(order), 8000, status="failed")
    order.evaluate("() => { razorpayWindow.events['payment.failed']({}); }")
    close_window(order)
    expect(order.locator(MESSAGE)).to_have_text("The payment failed. You can try again.")
    order.evaluate("() => { window.razorpayWindow = null; }")
    finish_payment(order, fake_razorpay.pay(open_window(order), 8000))
    expect_paid(order)


def test_closed_window_can_be_opened_again(order):  # AC6
    open_window(order)
    close_window(order)
    expect(order.locator(MESSAGE)).to_contain_text("not completed")
    expect(order.locator(PAY)).to_be_visible()


def test_closed_window_after_paying_shows_paid(order, fake_razorpay):  # AC8
    fake_razorpay.pay(open_window(order), 8000)
    close_window(order)
    expect_paid(order)


def test_double_tap_opens_one_window(order, fake_razorpay):  # AC7
    order.dblclick(PAY)
    order.wait_for_function("Boolean(window.razorpayWindow)")
    order.wait_for_timeout(200)
    assert order.evaluate("window.opened") == 1
    assert len(fake_razorpay.created) == 1


def test_internet_lost_after_paying(order, fake_razorpay):  # AC8
    result = fake_razorpay.pay(open_window(order), 8000)
    order.route("**/payment/*", lambda route: route.abort())
    finish_payment(order, result)
    expect(order.locator(MESSAGE)).to_contain_text("do not pay again")
    expect(order.locator(PAY)).to_be_hidden()  # so the customer cannot pay twice
    order.click(CHECK)
    expect(order.locator(MESSAGE)).to_contain_text("do not pay again")
    expect(order.locator(CHECK)).to_be_visible()
    order.unroute("**/payment/*")
    order.click(CHECK)
    expect_paid(order)


def test_opening_the_page_again_finds_the_payment(order, fake_razorpay):  # AC8
    fake_razorpay.pay(open_window(order), 8000)
    order.reload()
    expect_paid(order)


def test_processing_payment_asks_the_customer_to_wait(order, fake_razorpay):
    result = fake_razorpay.pay(open_window(order), 8000, status="authorized")
    finish_payment(order, result)
    expect(order.locator(MESSAGE)).to_contain_text("being processed")
    expect(order.locator(PAY)).to_be_hidden()
    fake_razorpay.payments[result["razorpay_order_id"]][0]["status"] = "captured"
    order.click(CHECK)
    expect_paid(order)


def test_fake_signature_is_refused(order, fake_razorpay):  # AC4
    razorpay_order_id = open_window(order)
    finish_payment(order, {
        "razorpay_payment_id": "pay_fake", "razorpay_order_id": razorpay_order_id,
        "razorpay_signature": "0" * 64,
    })
    expect(order.locator(MESSAGE)).to_contain_text("could not confirm")
    expect(order.locator(".order-status strong")).to_have_text("Pending payment")
    order.click(CHECK)
    expect(order.locator(MESSAGE)).to_have_text("No payment was found. You can pay now.")
    expect(order.locator(PAY)).to_be_visible()


def test_server_message_is_shown(app, order):  # AC14
    with app.app_context():
        get_db().execute("UPDATE menu_items SET is_available = 0 WHERE id = 7")
        get_db().commit()
    order.click(PAY)
    expect(order.locator(MESSAGE)).to_contain_text("Sold out: Masala Dosa")
    assert not order.evaluate("window.opened")


def test_no_internet_when_tapping_pay(order):  # AC9
    order.route("**/payment", lambda route: route.abort())
    order.click(PAY)
    expect(order.locator(MESSAGE)).to_contain_text("Your order is safe")
    expect(order.locator(PAY)).to_be_visible()


def test_payment_window_that_cannot_load(order):  # AC9
    order.evaluate("() => { window.Razorpay = undefined; }")
    order.click(PAY)
    expect(order.locator(MESSAGE)).to_contain_text("could not load")
