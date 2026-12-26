"""Tests for cart.js, menu.js and cart_page.js in a real browser (Microsoft Edge, hidden)."""

import threading

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app.db import get_db

DOSA, COFFEE = 7, 10


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        yield browser
        browser.close()


@pytest.fixture
def page(app, browser):
    """A phone-sized page connected to a real test server."""
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, args=(0.02,))  # stops quickly
    thread.start()
    context = browser.new_context(
        base_url=f"http://127.0.0.1:{server.server_port}", viewport={"width": 360, "height": 740}
    )
    context.set_default_timeout(5000)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield page
    context.close()
    server.shutdown()
    thread.join()
    server.server_close()
    assert errors == []  # no JavaScript errors in any test


def item(page, item_id):
    return page.locator(f'.quantity[data-item-id="{item_id}"]')


def add_and_open_cart(page, *item_ids):
    page.goto("/")
    for item_id in item_ids:
        item(page, item_id).locator(".add-button").click()
    page.click("#cart-bar")
    expect(page.locator("#cart-lines li")).to_have_count(len(item_ids))


def count_orders(app):
    with app.app_context():
        return get_db().execute("SELECT COUNT(*) FROM orders").fetchone()[0]


def set_available(app, item_id, value):
    with app.app_context():
        get_db().execute("UPDATE menu_items SET is_available = ? WHERE id = ?", (value, item_id))
        get_db().commit()


def assert_fits_phone(page):
    assert page.evaluate("document.documentElement.scrollWidth") <= 360


# --- Menu page ---

def test_menu_buttons_change_the_quantity(page):  # AC1, AC2
    page.goto("/")
    expect(page.locator(".add-button")).to_have_count(11)  # 12 items, 1 not available
    expect(page.locator("#cart-bar")).to_be_hidden()
    dosa = item(page, DOSA)
    dosa.locator(".add-button").click()
    expect(page.locator("#cart-count")).to_have_text("1 item")
    dosa.locator(".plus").click()
    expect(dosa.locator(".count")).to_have_text("2")
    expect(page.locator("#cart-count")).to_have_text("2 items")
    assert_fits_phone(page)  # AC11
    dosa.locator(".minus").click()
    dosa.locator(".minus").click()
    expect(dosa.locator(".add-button")).to_be_visible()
    expect(page.locator("#cart-bar")).to_be_hidden()


def test_quantity_stops_at_10(page):
    page.goto("/")
    dosa = item(page, DOSA)
    dosa.locator(".add-button").click()
    for _ in range(9):
        dosa.locator(".plus").click()
    expect(dosa.locator(".count")).to_have_text("10")
    expect(dosa.locator(".plus")).to_be_disabled()


def test_cart_is_kept_after_refresh(page):  # AC3
    page.goto("/")
    item(page, DOSA).locator(".add-button").click()
    page.reload()
    expect(item(page, DOSA).locator(".count")).to_have_text("1")


@pytest.mark.parametrize("saved", [
    "not json", "null", "5", '{"quantities": {"7": -3, "8": "x", "9": 500}}',
])
def test_damaged_cart_is_treated_as_empty(page, saved):
    page.goto("/")
    page.evaluate("text => localStorage.setItem('cart', text)", saved)
    page.reload()
    expect(page.locator("#cart-bar")).to_be_hidden()
    item(page, DOSA).locator(".add-button").click()  # the page still works
    expect(page.locator("#cart-count")).to_have_text("1 item")


# --- Cart page ---

def test_empty_cart_shows_a_message(page):
    page.goto("/cart")
    expect(page.locator("#cart-empty")).to_be_visible()
    expect(page.locator("#confirm-button")).to_be_hidden()


def test_cart_page_changes_quantities_and_removes_items(page):  # AC2, AC4
    add_and_open_cart(page, DOSA, COFFEE)
    expect(page.locator("#cart-total")).to_have_text("₹110")
    assert_fits_phone(page)  # AC11
    dosa = page.locator("#cart-lines li").first
    dosa.locator(".plus").click()
    expect(dosa.locator(".line-total")).to_have_text("₹160")
    expect(page.locator("#cart-total")).to_have_text("₹190")
    dosa.locator(".minus").click()
    expect(page.locator("#cart-total")).to_have_text("₹110")
    dosa.locator(".remove-button").click()
    expect(page.locator("#cart-total")).to_have_text("₹30")
    page.locator("#cart-lines li .remove-button").click()
    expect(page.locator("#cart-empty")).to_be_visible()


def test_full_order(app, page):  # AC5, AC13
    add_and_open_cart(page, DOSA, COFFEE)
    page.get_by_label("Takeaway").check()
    page.reload()  # the choice is kept
    expect(page.get_by_label("Takeaway")).to_be_checked()
    page.click("#confirm-button")
    page.wait_for_url("**/orders/*")
    expect(page.locator("main")).to_contain_text("Pending payment")
    expect(page.locator(".service-type")).to_have_text("Takeaway")
    expect(page.locator(".total-row strong")).to_have_text("₹110")
    assert_fits_phone(page)  # AC11
    assert count_orders(app) == 1
    page.go_back()  # the cart is empty after ordering
    expect(page.locator("#cart-empty")).to_be_visible()


def test_order_type_must_be_chosen(app, page):  # AC13
    add_and_open_cart(page, DOSA)
    page.click("#confirm-button")
    expect(page.locator("#cart-message")).to_have_text("Please choose Eat here or Takeaway.")
    assert count_orders(app) == 0


def test_double_tap_creates_one_order(app, page):  # AC8
    add_and_open_cart(page, DOSA)
    page.get_by_label("Eat here").check()
    page.dblclick("#confirm-button")
    page.wait_for_url("**/orders/*")
    assert count_orders(app) == 1


def test_lost_answer_then_retry_creates_one_order(app, page):  # AC8, AC12
    """The server saves the order, but the phone never gets the answer."""
    add_and_open_cart(page, DOSA)
    page.get_by_label("Eat here").check()

    def save_but_lose_answer(route):
        route.fetch()
        route.abort()

    page.route("**/api/orders", save_but_lose_answer)
    page.click("#confirm-button")
    expect(page.locator("#cart-message")).to_contain_text("Your cart is safe")
    assert count_orders(app) == 1
    page.unroute("**/api/orders")
    page.click("#confirm-button")
    page.wait_for_url("**/orders/*")
    assert count_orders(app) == 1


def test_cart_page_works_again_after_network_failure(page):  # AC12
    page.goto("/")
    item(page, DOSA).locator(".add-button").click()
    page.route("**/api/cart", lambda route: route.abort())
    page.click("#cart-bar")
    expect(page.locator("#cart-message")).to_contain_text("Your cart is safe")
    page.unroute("**/api/cart")
    page.click("#retry-button")
    expect(page.locator("#cart-total")).to_have_text("₹80")
    expect(page.locator("#cart-message")).to_be_hidden()


def test_late_answer_does_not_replace_a_newer_one(page):
    add_and_open_cart(page, DOSA)
    held = []
    page.route("**/api/cart", lambda route: held.append(route))
    plus = page.locator("#cart-lines .plus")
    plus.click()
    plus.click()
    while len(held) < 2:
        page.wait_for_timeout(20)
    held[1].continue_()  # the newer answer (3 dosas) arrives first
    expect(page.locator("#cart-total")).to_have_text("₹240")
    with page.expect_response("**/api/cart"):
        held[0].continue_()
    page.wait_for_timeout(100)
    expect(page.locator("#cart-total")).to_have_text("₹240")


def test_item_that_sells_out_can_be_removed(app, page):  # AC7
    add_and_open_cart(page, DOSA, COFFEE)
    page.get_by_label("Eat here").check()
    set_available(app, DOSA, 0)  # sells out while the cart page is open
    page.click("#confirm-button")
    expect(page.locator("#cart-message")).to_contain_text("Masala Dosa")
    expect(page.locator(".line-problem").first).to_have_text("Not available")
    expect(page.locator("#confirm-button")).to_be_disabled()
    assert count_orders(app) == 0
    page.locator("#cart-lines .remove-button").first.click()
    page.click("#confirm-button")
    page.wait_for_url("**/orders/*")
    assert count_orders(app) == 1
