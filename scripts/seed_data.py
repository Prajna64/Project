"""Loads the sample menu. Run with: python -m scripts.seed_data

Safe to run again: "ON CONFLICT ... DO NOTHING" skips rows that already exist,
so nothing is duplicated.
Wrong data, such as a negative price, still gives an error.
"""

from app import create_app
from app.db import create_tables, get_db

# category: [(name, description, price in rupees, is_veg, is_available)]
SAMPLE_MENU = {
    "Starters": [
        ("Veg Manchurian", "Fried vegetable balls in a spicy sauce", 140, 1, 1),
        ("Paneer Tikka", "Grilled paneer with spices", 180, 1, 1),
        ("Chicken 65", "Spicy deep-fried chicken", 190, 0, 1),
    ],
    "Main Course": [
        ("Veg Biryani", "Fragrant rice with vegetables", 170, 1, 1),
        ("Chicken Biryani", "Fragrant rice with chicken", 220, 0, 1),
        ("Paneer Butter Masala", "Paneer in a creamy tomato gravy", 200, 1, 1),
    ],
    "South Indian": [
        ("Masala Dosa", "Crispy dosa with potato filling", 80, 1, 1),
        ("Idli Vada", "Two idlis and one vada with sambar", 60, 1, 1),
        ("Set Dosa", "Soft dosas with chutney", 70, 1, 1),
    ],
    "Drinks": [
        ("Filter Coffee", "Hot South Indian coffee", 30, 1, 1),
        ("Fresh Lime Soda", "Sweet or salted", 50, 1, 1),
        ("Mango Lassi", "Chilled mango yogurt drink", 80, 1, 0),
    ],
}


def seed():
    create_tables()
    db = get_db()

    for sort_order, (category_name, items) in enumerate(SAMPLE_MENU.items(), start=1):
        db.execute(
            """
            INSERT INTO categories (name, sort_order) VALUES (?, ?)
            ON CONFLICT (name) DO NOTHING
            """,
            (category_name, sort_order),
        )
        category = db.execute(
            "SELECT id FROM categories WHERE name = ?", (category_name,)
        ).fetchone()

        for name, description, rupees, is_veg, is_available in items:
            db.execute(
                """
                INSERT INTO menu_items
                    (category_id, name, description, price_paise, is_veg, is_available)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (category_id, name) DO NOTHING
                """,
                (category["id"], name, description, rupees * 100, is_veg, is_available),
            )

    db.commit()


if __name__ == "__main__":
    with create_app().app_context():
        seed()
    print("Sample menu is ready.")
