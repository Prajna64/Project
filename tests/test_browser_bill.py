"""Tests for the takeaway charge and the bill in a real browser."""

import pytest
from playwright.sync_api import expect

from test_browser import COFFEE, DOSA, add_and_open_cart, assert_fits_phone, set_available


def test_choice_changes_the_total(page):  # AC2, AC3, AC4
    add_and_open_cart(page, DOSA, COFFEE)
    expect(page.locator(".order-types")).to_contain_text("Takeaway (+₹10 per piece)")
    charge = page.locator("#cart-takeaway")
    expect(charge).to_be_hidden()
    expect(page.locator("#cart-total")).to_have_text("₹110")

    page.get_by_label("Takeaway").check()
    expect(charge).to_contain_text("Takeaway charge (2 × ₹10)")
    expect(page.locator("#cart-takeaway-charge")).to_have_text("₹20")
    expect(page.locator("#cart-items-total")).to_have_text("₹110")
    expect(page.locator("#cart-total")).to_have_text("₹130")
    assert_fits_phone(page)  # AC14

    page.locator("#cart-lines .plus").first.click()  # one more dosa
    expect(charge).to_contain_text("(3 × ₹10)")
    expect(page.locator("#cart-total")).to_have_text("₹220")

    page.get_by_label("Eat here").check()
    expect(charge).to_be_hidden()
    expect(page.locator("#cart-total")).to_have_text("₹190")


def test_unavailable_item_is_not_charged(app, page):  # AC12
    add_and_open_cart(page, DOSA, COFFEE)
    set_available(app, DOSA, 0)
    page.get_by_label("Takeaway").check()
    expect(page.locator("#cart-total")).to_have_text("₹40")
    expect(page.locator("#confirm-button")).to_be_disabled()


def test_lost_connection_while_choosing(page):  # AC3
    """An old total must never be confirmed. Trying again shows the new total."""
    add_and_open_cart(page, DOSA)
    page.route("**/api/cart", lambda route: route.abort())
    page.get_by_label("Takeaway").check()
    expect(page.locator("#cart-message")).to_contain_text("Your cart is safe")
    expect(page.locator("#confirm-button")).to_be_disabled()
    page.unroute("**/api/cart")
    page.click("#retry-button")
    expect(page.locator("#cart-total")).to_have_text("₹90")
    expect(page.locator("#confirm-button")).to_be_enabled()


@pytest.mark.parametrize("choice, total, has_charge", [
    ("Takeaway", "₹90", True), ("Eat here", "₹80", False),
])
def test_bill_on_the_order_page(page, choice, total, has_charge):  # AC5, AC7, AC9
    add_and_open_cart(page, DOSA)
    page.get_by_label(choice).check()
    page.click("#confirm-button")
    page.wait_for_url("**/orders/*")
    expect(page.locator(".total-row strong")).to_have_text(total)
    expect(page.locator("#pay-button")).to_have_text(f"Pay {total}")
    expect(page.get_by_text("Takeaway charge")).to_have_count(1 if has_charge else 0)
    expect(page.locator(".gst-details")).to_contain_text("CGST 2.5%")
    expect(page.locator(".sample-note")).to_be_visible()
    assert_fits_phone(page)  # AC14
