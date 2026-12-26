-- "IF NOT EXISTS" keeps existing data safe when this runs again.

CREATE TABLE IF NOT EXISTS categories (
    id         INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS menu_items (
    id           INTEGER PRIMARY KEY,
    category_id  INTEGER NOT NULL REFERENCES categories (id),
    name         TEXT    NOT NULL,
    description  TEXT    NOT NULL DEFAULT '',
    price_paise  INTEGER NOT NULL CHECK (price_paise > 0),  -- Rs 120.00 = 12000
    is_veg       INTEGER NOT NULL CHECK (is_veg IN (0, 1)),
    is_available INTEGER NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1)),
    UNIQUE (category_id, name)
);
