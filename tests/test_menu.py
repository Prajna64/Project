"""Tests for app/routes/menu.py: show_menu, show_not_found and get_menu."""

import sqlite3

import pytest

from app.db import create_tables, get_db
from app.routes.menu import get_menu


def open_menu(app):
    return app.test_client().get("/")


# --- show_menu ---

def test_menu_opens_without_table_or_login(app):  # AC2
    response = open_menu(app)
    assert response.status_code == 200
    assert "Test Restaurant" in response.text
    assert "Self Service" in response.text
    assert "Table" not in response.text


def test_page_shows_item_details(app):  # AC3
    page = open_menu(app).text
    dosa = page[page.index("Masala Dosa"):page.index("Idli Vada")]
    assert "Crispy dosa with potato filling" in dosa
    assert "₹80" in dosa
    assert page.count('class="food-type veg"') == 10
    assert page.count('class="food-type non-veg"') == 2


def test_only_unavailable_item_is_marked(app):  # AC4
    page = open_menu(app).text
    assert page.count("Not available") == 1
    assert page.index("Not available") > page.index("Mango Lassi")


def test_empty_menu_shows_a_message(app):
    with app.app_context():
        get_db().execute("DELETE FROM menu_items")
        get_db().commit()
    response = open_menu(app)
    assert response.status_code == 200
    assert "The menu is not ready yet" in response.text


def test_special_characters_are_shown_as_text(app):
    with app.app_context():
        get_db().execute("UPDATE menu_items SET name = '<script>bad</script>' WHERE id = 1")
        get_db().commit()
    page = open_menu(app).text
    assert "<script>" not in page
    assert "&lt;script&gt;" in page


def test_menu_fails_without_database_tables(empty_app):
    with pytest.raises(sqlite3.OperationalError):
        open_menu(empty_app)


# --- show_not_found ---

@pytest.mark.parametrize("link", [
    "/wrong-page",
    "/t/old-table-code",  # links from the old table QR codes
    "/" + "x" * 2000,     # very long link
], ids=["wrong", "old-table-link", "very-long"])
def test_wrong_link_shows_friendly_page(app, link):  # AC5
    response = app.test_client().get(link)
    assert response.status_code == 404
    assert "Page not found" in response.text
    assert "near the billing counter" in response.text


# --- get_menu ---

def test_get_menu_groups_items_in_order(app):  # AC3
    with app.app_context():
        menu = get_menu()
    names = {c["name"]: [dish["name"] for dish in c["dishes"]] for c in menu}
    assert list(names) == ["Starters", "Main Course", "South Indian", "Drinks"]
    assert names["Drinks"] == ["Filter Coffee", "Fresh Lime Soda", "Mango Lassi"]


def test_get_menu_skips_category_without_items(app):
    with app.app_context():
        get_db().execute("INSERT INTO categories (name, sort_order) VALUES ('Desserts', 5)")
        assert "Desserts" not in [category["name"] for category in get_menu()]


def test_get_menu_is_empty_without_items(empty_app):
    with empty_app.app_context():
        create_tables()
        assert get_menu() == []


def test_get_menu_fails_without_database_tables(empty_app):
    with empty_app.app_context(), pytest.raises(sqlite3.OperationalError):
        get_menu()
