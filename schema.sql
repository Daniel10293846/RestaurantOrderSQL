-- Database schema: run once to create the tables.
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS restaurants;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE restaurants (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL,
    cuisine TEXT NOT NULL,
    area    TEXT NOT NULL
);

CREATE TABLE menu_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
    name          TEXT NOT NULL,
    price_pence   INTEGER NOT NULL CHECK (price_pence > 0)
);

CREATE TABLE orders (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id   INTEGER NOT NULL REFERENCES customers(id),
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
    status        TEXT NOT NULL DEFAULT 'placed'
                  CHECK (status IN ('placed', 'preparing', 'on_the_way', 'delivered')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    delivered_at  TEXT DEFAULT NULL
);

CREATE TABLE order_items (
    order_id     INTEGER NOT NULL REFERENCES orders(id),
    menu_item_id INTEGER NOT NULL REFERENCES menu_items(id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (order_id, menu_item_id)
);

-- An index makes "all orders for one customer" fast.
CREATE INDEX idx_orders_customer ON orders(customer_id);
