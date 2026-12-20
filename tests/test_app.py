import pytest

import queries


# ---------- Restaurants and orders ----------

def test_list_restaurants(client):
    res = client.get("/restaurants")
    assert res.status_code == 200
    assert len(res.get_json()) == 3


def test_filter_restaurants_by_area(client):
    names = [r["name"] for r in client.get("/restaurants?area=Paddington").get_json()]
    assert names == ["Curry Corner", "Dragon Noodle Bar"]


def test_place_and_get_order(client):
    res = client.post("/orders", json={
        "customer_id": 1, "restaurant_id": 2,
        "items": [{"menu_item_id": 3, "quantity": 2}],
    })
    assert res.status_code == 201
    order = client.get(f"/orders/{res.get_json()['order_id']}").get_json()
    assert order["total_pence"] == 999 * 2
    assert order["status"] == "placed"


def test_bad_order_is_rejected(client):
    assert client.post("/orders", json={"customer_id": 1}).status_code == 400


def test_missing_order_returns_404(client):
    assert client.get("/orders/999").status_code == 404


# ---------- Customer history, statistics and status updates ----------

def test_customer_orders(conn):
    orders = queries.customer_orders(conn, 2)
    assert [o["order_id"] for o in orders] == [5, 3]
    assert orders[0]["restaurant"] == "Dragon Noodle Bar"


def test_top_restaurants(conn):
    top = queries.top_restaurants(conn, limit=1)
    assert top == [{"restaurant": "Dragon Noodle Bar", "order_count": 3}]


def test_revenue_by_restaurant(conn):
    revenue = {r["restaurant"]: r["revenue_pence"] for r in queries.revenue_by_restaurant(conn)}
    # delivered orders only: order 1 (1150 + 2*650), order 5 (3*650), order 2 (999 + 450)
    assert revenue["Dragon Noodle Bar"] == 1150 + 1300 + 1950
    assert revenue["Pizza Piazza"] == 999 + 450
    assert "Curry Corner" not in revenue  # its only order isn't delivered yet


def test_update_status(client):
    res = client.patch("/orders/4/status", json={"status": "preparing"})
    assert res.status_code == 200
    assert client.get("/orders/4").get_json()["status"] == "preparing"
    assert client.patch("/orders/999/status", json={"status": "preparing"}).status_code == 404


def test_average_order_value(conn):
    avg_order_value = {r["restaurant"]: r["avg_order_value"] for r in queries.average_order_value(conn)}
    assert avg_order_value["Dragon Noodle Bar"] == (1150 + 1300 + 2300 + 1950) / 3.0
    assert avg_order_value["Pizza Piazza"] == (999 + 450) / 1.0
    assert avg_order_value["Curry Corner"] == (1850.0) / 1.0


def test_delivered_sets_delivered_at(conn):
    # order 4 starts as 'placed', so delivered_at is empty
    before = conn.execute("SELECT delivered_at FROM orders WHERE id = ?", (4,)).fetchone()
    assert before["delivered_at"] is None

    assert queries.update_status(conn, 4, "delivered") is True

    after = conn.execute("SELECT status, delivered_at FROM orders WHERE id = ?", (4,)).fetchone()
    assert after["status"] == "delivered"
    assert after["delivered_at"] is not None


def test_other_status_does_not_set_delivered_at(conn):
    assert queries.update_status(conn, 4, "preparing") is True

    row = conn.execute("SELECT status, delivered_at FROM orders WHERE id = ?", (4,)).fetchone()
    assert row["status"] == "preparing"
    assert row["delivered_at"] is None


def test_deliver_time_lists_every_order(conn):
    rows = queries.deliver_time(conn)
    assert len(rows) == 5  # one row per order in seed.sql
    for row in rows:
        assert set(row) == {"creation_time", "delivered_time"}
        assert row["creation_time"] is not None
        assert row["delivered_time"] is None  # nothing has been delivered through the API yet


def test_deliver_time_after_delivery(conn):
    queries.update_status(conn, 4, "delivered")

    delivered = [r for r in queries.deliver_time(conn) if r["delivered_time"] is not None]
    assert len(delivered) == 1
    assert delivered[0]["delivered_time"] >= delivered[0]["creation_time"]


def test_deliver_time_endpoint(client):
    res = client.get("/orders/deliver-time")
    assert res.status_code == 200
    assert len(res.get_json()) == 5


def test_full_order_lifecycle(client):
    """Integration test: one order goes through the whole API, from placing it to delivery."""
    revenue_before = {r["restaurant"]: r["revenue_pence"] for r in client.get("/stats/revenue").get_json()}

    # 1. Chloe (customer 3) orders 2 Margheritas and 1 Garlic Bread from Pizza Piazza
    res = client.post("/orders", json={
        "customer_id": 3,
        "restaurant_id": 2,
        "items": [{"menu_item_id": 3, "quantity": 2}, {"menu_item_id": 4, "quantity": 1}],
    })
    assert res.status_code == 201
    order_id = res.get_json()["order_id"]

    # 2. The order can be fetched with the right details and total
    order = client.get(f"/orders/{order_id}").get_json()
    assert order["customer"] == "Chloe"
    assert order["restaurant"] == "Pizza Piazza"
    assert order["status"] == "placed"
    assert order["total_pence"] == 999 * 2 + 450

    # 3. It appears first in Chloe's order history
    history = client.get("/customers/3/orders").get_json()
    assert history[0] == {"order_id": order_id, "restaurant": "Pizza Piazza", "status": "placed"}

    # 4. It moves through every status in order
    for status in ["preparing", "on_the_way", "delivered"]:
        res = client.patch(f"/orders/{order_id}/status", json={"status": status})
        assert res.status_code == 200
        assert client.get(f"/orders/{order_id}").get_json()["status"] == status

    # 5. Once delivered, it counts towards Pizza Piazza's revenue
    revenue_after = {r["restaurant"]: r["revenue_pence"] for r in client.get("/stats/revenue").get_json()}
    assert revenue_after["Pizza Piazza"] == revenue_before["Pizza Piazza"] + 999 * 2 + 450

    # 6. Its delivery time was recorded
    delivered = [r for r in client.get("/orders/deliver-time").get_json() if r["delivered_time"] is not None]
    assert len(delivered) == 1