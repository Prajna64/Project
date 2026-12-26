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

-- A confirmed order. It gets a token only after payment (Feature 4).
CREATE TABLE IF NOT EXISTS orders (
    id           INTEGER PRIMARY KEY,
    public_id    TEXT    NOT NULL UNIQUE,  -- random code used in the order page link
    checkout_key TEXT    NOT NULL UNIQUE,  -- stops a double tap from creating two orders
    order_type   TEXT    NOT NULL CHECK (order_type IN ('eat_here', 'takeaway')),
    status       TEXT    NOT NULL DEFAULT 'pending_payment',
    total_paise  INTEGER NOT NULL CHECK (total_paise > 0),
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- The name and price are copied here, so menu changes do not change old orders.
CREATE TABLE IF NOT EXISTS order_items (
    id               INTEGER PRIMARY KEY,
    order_id         INTEGER NOT NULL REFERENCES orders (id),
    menu_item_id     INTEGER NOT NULL REFERENCES menu_items (id),
    item_name        TEXT    NOT NULL,
    unit_price_paise INTEGER NOT NULL CHECK (unit_price_paise > 0),
    quantity         INTEGER NOT NULL CHECK (quantity > 0)
);

-- One row per order, created when the customer first taps Pay.
CREATE TABLE IF NOT EXISTS payments (
    id                  INTEGER PRIMARY KEY,
    order_id            INTEGER NOT NULL UNIQUE REFERENCES orders (id),
    razorpay_order_id   TEXT    NOT NULL UNIQUE,
    razorpay_payment_id TEXT    UNIQUE,  -- empty until paid
    amount_paise        INTEGER NOT NULL CHECK (amount_paise > 0),
    created_at          TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,  -- UTC
    paid_at             TEXT    -- UTC, empty until paid
);

-- One token per paid order. The same number cannot be used twice on one day.
CREATE TABLE IF NOT EXISTS tokens (
    id           INTEGER PRIMARY KEY,
    order_id     INTEGER NOT NULL UNIQUE REFERENCES orders (id),
    token_date   TEXT    NOT NULL,  -- date in India, such as 2026-12-26
    token_number INTEGER NOT NULL CHECK (token_number > 0),
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,  -- UTC
    UNIQUE (token_date, token_number)
);

-- Kitchen progress of a paid order (Feature 5). A paid order with no row here is "new".
CREATE TABLE IF NOT EXISTS kitchen_orders (
    order_id   INTEGER PRIMARY KEY REFERENCES orders (id),
    status     TEXT    NOT NULL DEFAULT 'new'
               CHECK (status IN ('new', 'preparing', 'ready', 'collected')),
    updated_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- Takeaway charge and GST of an order (Feature 6). An order made before Feature 6 has no row here.
-- The values are copied here, so later changes do not change old bills.
CREATE TABLE IF NOT EXISTS order_bills (
    order_id               INTEGER PRIMARY KEY REFERENCES orders (id),
    charge_per_piece_paise INTEGER NOT NULL CHECK (charge_per_piece_paise >= 0),
    takeaway_charge_paise  INTEGER NOT NULL CHECK (takeaway_charge_paise >= 0),
    gst_rate               INTEGER NOT NULL CHECK (gst_rate >= 0),  -- 500 = 5%
    cgst_paise             INTEGER NOT NULL CHECK (cgst_paise >= 0),
    sgst_paise             INTEGER NOT NULL CHECK (sgst_paise >= 0),
    gstin                  TEXT    NOT NULL
);
