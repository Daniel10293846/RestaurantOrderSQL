"""Database queries for the order API. All SQL lives here, so app.py stays simple."""


# ---------- Restaurants and orders ----------

def list_restaurants(conn, area=None):
    """All restaurants, optionally filtered by area."""
    if area:
        rows = conn.execute(
            "SELECT id, name, cuisine, area FROM restaurants WHERE area = ? ORDER BY name",
            (area,),  # always use ? parameters, never f-strings (prevents SQL injection)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, cuisine, area FROM restaurants ORDER BY name"
        ).fetchall()
    return [dict(r) for r in rows]


def create_order(conn, customer_id, restaurant_id, items):
    """Insert an order and its items in one transaction.

    items: list of {"menu_item_id": int, "quantity": int}
    """
    with conn:  # commits if everything succeeds, rolls back if anything fails
        cur = conn.execute(
            "INSERT INTO orders (customer_id, restaurant_id) VALUES (?, ?)",
            (customer_id, restaurant_id),
        )
        order_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO order_items (order_id, menu_item_id, quantity) VALUES (?, ?, ?)",
            [(order_id, i["menu_item_id"], i["quantity"]) for i in items],
        )
    return order_id


def get_order(conn, order_id):
    """One order with its items and total."""
    order = conn.execute(
        """
        SELECT o.id, o.status, o.created_at, c.name AS customer, r.name AS restaurant
        FROM orders o
        JOIN customers c   ON c.id = o.customer_id
        JOIN restaurants r ON r.id = o.restaurant_id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if order is None:
        return None
    items = conn.execute(
        """
        SELECT m.name, oi.quantity, m.price_pence * oi.quantity AS line_total_pence
        FROM order_items oi
        JOIN menu_items m ON m.id = oi.menu_item_id
        WHERE oi.order_id = ?
        """,
        (order_id,),
    ).fetchall()
    result = dict(order)
    result["items"] = [dict(i) for i in items]
    result["total_pence"] = sum(i["line_total_pence"] for i in items)
    return result


# ---------- Customer history, statistics and status updates ----------

def customer_orders(conn, customer_id):
    order = conn.execute(
        """
        SELECT o.id, r.name, o.status
        FROM orders o
        JOIN restaurants r ON o.restaurant_id = r.id
        WHERE o.customer_id = ?
        ORDER BY o.id DESC
        """,
        (customer_id,)
    )
    result = [dict(r) for r in order.fetchall()]
    for r in result:
        r["order_id"] = r.pop("id")
        r["restaurant"] = r.pop("name")
        r["status"] = r.pop("status")
    return result


def top_restaurants(conn, limit=3):
    restaurants = conn.execute(
        """
        SELECT r.name AS restaurant, COUNT(*) AS order_count
        FROM restaurants r
        JOIN orders o ON r.id = o.restaurant_id
        GROUP BY r.id
        ORDER BY order_count DESC
        LIMIT ?
        """,
        (limit,)
    )
    return [dict(r) for r in restaurants.fetchall()]


def revenue_by_restaurant(conn):
    revenue = conn.execute(
        """
        SELECT r.name AS restaurant, SUM(mi.price_pence * oi.quantity) as revenue_pence
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN menu_items mi ON mi.id = oi.menu_item_id
        JOIN restaurants r ON r.id = o.restaurant_id
        WHERE o.status = 'delivered'
        GROUP BY r.id
        ORDER BY revenue_pence DESC
        """
    )
    return [dict(r) for r in revenue.fetchall()]


def update_status(conn, order_id, new_status):
    if (new_status == 'delivered'): 
        with conn:
            cur = conn.execute(
                """
                UPDATE orders
                SET status = ?, delivered_at = (datetime('now'))
                WHERE id = ?
                """,
                (new_status, order_id)
            )
    else:
        with conn:
            cur = conn.execute(
                """
                UPDATE orders
                SET status = ?
                WHERE id = ?
                """,
                (new_status, order_id)
            )
    return (cur.rowcount > 0)


def average_order_value(conn):
    avg_order_value = conn.execute(
        """
        WITH step1 AS (
            SELECT r.name as restaurant, r.id as r_id, SUM(mi.price_pence * oi.quantity) as revenue_pence
            FROM orders o
            JOIN order_items oi ON oi.order_id = o.id
            JOIN menu_items mi ON mi.id = oi.menu_item_id
            JOIN restaurants r ON r.id = o.restaurant_id
            GROUP BY o.id
        )
        SELECT restaurant, AVG(revenue_pence) as avg_order_value
        FROM step1
        GROUP BY r_id
        ORDER BY avg_order_value DESC
        """
    )
    return [dict(r) for r in avg_order_value.fetchall()]

def deliver_time(conn):
    deliver_time = conn.execute(
        """
        SELECT o.created_at as creation_time, o.delivered_at as delivered_time
        FROM orders o
        """
    )
    return [dict(r) for r in deliver_time.fetchall()]

