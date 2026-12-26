"""Tests for the practice server, and that the real app never uses it."""

import threading
from pathlib import Path

import pytest
from playwright.sync_api import expect
from werkzeug.serving import make_server

from scripts.practice_server import (
    PRACTICE_DATABASE, PRACTICE_KITCHEN_PASSWORD, create_practice_app
)
from test_browser_token import confirm_order

PROJECT = Path(__file__).resolve().parent.parent


@pytest.fixture
def practice_app(tmp_path, fake_razorpay):
    """The fake_razorpay fixture puts the real Razorpay functions back after the test."""
    return create_practice_app(tmp_path / "practice.db")


@pytest.fixture
def practice_page(practice_app, browser):
    server = make_server("127.0.0.1", 0, practice_app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, args=(0.02,))
    thread.start()
    context = browser.new_context(
        base_url=f"http://127.0.0.1:{server.server_port}", viewport={"width": 360, "height": 740}
    )
    context.set_default_timeout(5000)
    yield context.new_page()
    context.close()
    server.shutdown()
    thread.join()
    server.server_close()


def test_practice_payment_gives_a_token(practice_page):
    page = practice_page
    confirm_order(page)
    page.click("#pay-button")
    page.click("#practice-fail")
    expect(page.locator("#practice-message")).to_contain_text("failed")
    page.click("#practice-close")
    expect(page.locator("#payment-message")).to_have_text("The payment failed. You can try again.")
    expect(page.locator(".token-number")).to_have_count(0)
    page.click("#pay-button")
    page.click("#practice-pay")
    expect(page.locator(".token-number")).to_have_text("1")


def test_practice_payment_for_an_unknown_order(practice_app):
    response = practice_app.test_client().post(
        "/practice/pay", json={"order_id": "order_wrong", "success": True}
    )
    assert response.status_code == 404


def test_practice_uses_its_own_database(app):
    assert PRACTICE_DATABASE.name == "practice.db"
    assert "restaurant.db" not in str(PRACTICE_DATABASE)


def test_real_app_has_no_practice_payment(app):
    client = app.test_client()
    assert client.post("/practice/pay", json={}).status_code == 404
    assert client.get("/practice/checkout.js").status_code == 404
    files = [PROJECT / "run.py", *(PROJECT / "app").rglob("*.*")]
    code = [file for file in files if file.suffix in {".py", ".html", ".js"}]
    assert code
    assert all("practice" not in file.read_text(encoding="utf-8").lower() for file in code)


def test_practice_kitchen_login(practice_app):
    client = practice_app.test_client()
    response = client.post("/kitchen/login", data={"password": PRACTICE_KITCHEN_PASSWORD})
    assert response.location == "/kitchen"
    assert client.get("/kitchen").status_code == 200
