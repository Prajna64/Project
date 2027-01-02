"""Shared test setup. Every test gets its own temporary database."""

import hashlib
import hmac
import threading

import pytest
from playwright.sync_api import Error as PlaywrightError, sync_playwright
from werkzeug.serving import make_server

from app import create_app, razorpay_api
from scripts.seed_data import seed

SECRET = "fake-secret-for-tests"
KITCHEN_PASSWORD = "test-kitchen"

# A pretend payment window. Tests call its functions to act like the customer.
FAKE_CHECKOUT = """
window.Razorpay = class {
  constructor(options) { this.options = options; this.events = {}; }
  on(name, action) { this.events[name] = action; }
  open() { window.opened = (window.opened || 0) + 1; window.razorpayWindow = this; }
};
"""


class FakeRazorpay:
    """Acts like Razorpay's server, without using the internet."""

    def __init__(self):
        self.created = []   # (amount, receipt) of each Razorpay order
        self.payments = {}  # Razorpay order id -> list of payment attempts

    def create_order(self, amount_paise, receipt):
        self.created.append((amount_paise, receipt))
        razorpay_order_id = f"order_{receipt}{len(self.created)}"
        self.payments[razorpay_order_id] = []
        return razorpay_order_id

    def get_payments(self, razorpay_order_id):
        return self.payments[razorpay_order_id]

    def pay(self, razorpay_order_id, amount, **changes):
        """Add a payment and return what the Razorpay window gives the phone."""
        payment = {
            "id": f"pay_{len(self.payments[razorpay_order_id]) + 1}{razorpay_order_id[-8:].replace('_', '0').replace('-', '0')}",
            "order_id": razorpay_order_id,
            "amount": amount, "currency": "INR", "status": "captured", **changes,
        }
        self.payments[razorpay_order_id].append(payment)
        return {
            "razorpay_payment_id": payment["id"],
            "razorpay_order_id": razorpay_order_id,
            "razorpay_signature": sign(razorpay_order_id, payment["id"]),
        }


def sign(razorpay_order_id, payment_id, secret=SECRET):
    text = f"{razorpay_order_id}|{payment_id}"
    return hmac.new(secret.encode(), text.encode(), hashlib.sha256).hexdigest()


@pytest.fixture
def fake_razorpay(monkeypatch):
    fake = FakeRazorpay()
    monkeypatch.setattr(razorpay_api, "create_razorpay_order", fake.create_order)
    monkeypatch.setattr(razorpay_api, "get_razorpay_payments", fake.get_payments)
    return fake


@pytest.fixture
def empty_app(tmp_path):
    """An app whose database has no tables yet."""
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "BASE_URL": "http://example.test/",
        "RESTAURANT_NAME": "Test Restaurant",
        "RAZORPAY_KEY_ID": "rzp_test_fake",  # tests never use the real keys
        "RAZORPAY_KEY_SECRET": SECRET,
        "KITCHEN_PASSWORD": KITCHEN_PASSWORD,
        "SECRET_KEY": "fake-cookie-key",
    })


@pytest.fixture
def app(empty_app):
    """An app with the sample menu loaded."""
    with empty_app.app_context():
        seed()
    return empty_app


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(channel="msedge")
        except PlaywrightError as error:
            if "is not found" not in str(error):
                raise  # Edge is installed but has another problem
            browser = playwright.chromium.launch(channel="chrome")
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
    # Tests never load the real Razorpay window.
    context.route(
        "https://checkout.razorpay.com/**",
        lambda route: route.fulfill(content_type="text/javascript", body=FAKE_CHECKOUT),
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield page
    context.close()
    server.shutdown()
    thread.join()
    server.server_close()
    assert errors == []  # no JavaScript errors in any test
