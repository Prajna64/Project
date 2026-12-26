"""Tests for the kitchen dashboard and the customer's progress line in a real browser.

The browser's clock is moved forward, so tests do not wait 5 seconds for each refresh.
"""

import pytest
from playwright.sync_api import expect

from conftest import KITCHEN_PASSWORD
from test_browser import assert_fits_phone
from test_kitchen import listed, log_in, move
from test_payments import new_order, run_sql
from test_tokens import new_orders, pay

COUNT_SOUNDS = """
window.sounds = 0;
const start = OscillatorNode.prototype.start;
OscillatorNode.prototype.start = function (...args) { window.sounds += 1; return start.apply(this, args); };
"""


def card(page, status, token):
    return page.locator(f'#group-{status} [data-token="{token}"]')


def next_refresh(page):
    page.clock.fast_forward(5000)


def open_kitchen(page):
    page.clock.install()
    page.goto("/kitchen")
    page.fill("#password", KITCHEN_PASSWORD)
    page.click("text=Log in")
    page.wait_for_url("**/kitchen")


@pytest.fixture
def two_paid(app, fake_razorpay):
    for order_url in new_orders(app, 2):
        pay(app, fake_razorpay, order_url)


def test_login_page(page):  # AC10, AC11, AC16
    page.goto("/kitchen")
    page.wait_for_url("**/kitchen/login")
    page.fill("#password", "wrong")
    page.click("text=Log in")
    expect(page.locator(".error-message")).to_have_text("Wrong password.")
    assert_fits_phone(page)
    page.fill("#password", KITCHEN_PASSWORD)
    page.click("text=Log in")
    page.wait_for_url("**/kitchen")
    page.click("text=Log out")
    page.wait_for_url("**/kitchen/login")


def test_new_order_appears_with_one_sound(app, page, fake_razorpay):  # AC1, AC4, AC14, AC17
    page.add_init_script(COUNT_SOUNDS)
    open_kitchen(page)
    expect(page.locator("#no-orders")).to_be_visible()
    page.click("#sound-button")
    expect(page.locator("#sound-button")).to_have_text("Sound is on")
    assert page.evaluate("sounds") == 1  # the test sound

    pay(app, fake_razorpay, new_order(app))
    next_refresh(page)
    new_card = card(page, "new", 1)
    expect(new_card).to_contain_text("2 × Masala Dosa")
    expect(new_card).to_contain_text("Eat here")
    expect(page.locator("#no-orders")).to_be_hidden()
    assert page.evaluate("sounds") == 2
    with page.expect_response("**/api/kitchen/orders"):
        next_refresh(page)
    new_card.get_by_role("button", name="Start preparing").click()
    expect(card(page, "preparing", 1)).to_be_visible()
    assert page.evaluate("sounds") == 2


def test_buttons_move_the_order_and_undo(page, two_paid):  # AC3, AC5, AC8, AC9
    open_kitchen(page)
    expect(page.locator("#group-new .kitchen-token")).to_have_text(["1", "2"])
    for button, status in [
        ("Start preparing", "preparing"), ("Mark ready", "ready"), ("Collected", "collected"),
        ("Undo", "ready"), ("Undo", "preparing"),
    ]:
        page.get_by_role("button", name=f"{button}, token 1", exact=True).click()
        expect(card(page, status, 1)).to_be_visible()
        expect(page.locator('[data-token="1"]')).to_have_count(1)
        page.clock.fast_forward(600)  # the screen ignores very quick second taps
    page.reload()
    expect(card(page, "preparing", 1)).to_be_visible()
    expect(card(page, "new", 2)).to_be_visible()


def test_double_tap_does_not_move_the_next_order(app, page, two_paid):  # AC7
    open_kitchen(page)
    button = card(page, "new", 1).locator(".main-button")
    button.scroll_into_view_if_needed()
    box = button.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.clock.pause_at(page.evaluate("Date.now() + 1000"))  # both taps happen at the same time
    page.mouse.click(x, y)
    expect(card(page, "preparing", 1)).to_be_visible()
    page.mouse.click(x, y)  # token 2 is now under the finger
    page.clock.resume()
    with page.expect_response("**/api/kitchen/orders"):
        next_refresh(page)
    assert listed(log_in(app)) == [(1, "preparing"), (2, "new")]


def test_two_screens(app, page, two_paid):  # AC7
    open_kitchen(page)
    expect(card(page, "new", 1)).to_be_visible()
    move(log_in(app), 1, "new", "preparing")
    card(page, "new", 1).locator(".main-button").click()
    expect(page.locator("#kitchen-message")).to_contain_text("already changed")
    expect(card(page, "preparing", 1)).to_be_visible()


@pytest.mark.parametrize("problem", ["no internet", "server error"])
def test_connection_warning(page, two_paid, problem):  # AC13
    open_kitchen(page)
    warning = page.locator("#connection-warning")
    expect(card(page, "new", 1)).to_be_visible()
    expect(warning).to_be_hidden()

    def fail(route):
        route.abort() if problem == "no internet" else route.fulfill(status=500, body="error")

    page.route("**/api/kitchen/**", fail)
    next_refresh(page)
    expect(warning).to_be_visible()
    page.unroute("**/api/kitchen/**")
    next_refresh(page)
    expect(warning).to_be_hidden()


def test_failed_tap_is_reported(page, two_paid):  # AC13
    open_kitchen(page)
    page.route("**/status", lambda route: route.abort())
    card(page, "new", 1).locator(".main-button").click()
    expect(page.locator("#kitchen-message")).to_contain_text("Token 1 may not be saved")
    expect(card(page, "new", 1).locator(".main-button")).to_be_enabled()


def test_ended_login_returns_to_the_login_page(page, two_paid):  # AC10
    open_kitchen(page)
    expect(card(page, "new", 1)).to_be_visible()
    page.context.clear_cookies()
    next_refresh(page)
    page.wait_for_url("**/kitchen/login")


@pytest.mark.parametrize("width", [360, 768, 1280])
def test_dashboard_fits_the_screen(app, page, two_paid, width):  # AC16
    run_sql(app, "UPDATE tokens SET token_number = 1234 WHERE order_id = 1")
    run_sql(app, "UPDATE order_items SET item_name = 'Extraspicypaneertikkamasalawithoutonions'")
    page.set_viewport_size({"width": width, "height": 800})
    open_kitchen(page)
    expect(card(page, "new", 1234)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_customer_page_follows_the_kitchen(app, page, fake_razorpay):  # AC12
    order_url = new_order(app)
    pay(app, fake_razorpay, order_url)
    staff = log_in(app)
    page.clock.install()
    page.goto(order_url)
    line = page.locator("#kitchen-status")
    expect(line).to_have_text("Order received")
    move(staff, 1, "new", "preparing")
    next_refresh(page)
    expect(line).to_have_text("Preparing your food")
    page.route("**/status", lambda route: route.abort())  # the internet stops for a moment
    next_refresh(page)
    page.unroute("**/status")
    move(staff, 1, "preparing", "ready")
    next_refresh(page)
    expect(line).to_have_text("Ready. Please collect it at the counter.")
    assert_fits_phone(page)
    move(staff, 1, "ready", "collected")
    next_refresh(page)
    expect(line).to_have_text("Collected")
