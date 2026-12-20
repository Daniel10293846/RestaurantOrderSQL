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
