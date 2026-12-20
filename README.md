# Restaurant Order API

![tests](https://github.com/Daniel10293846/RestaurantOrderSQL/actions/workflows/ci.yml/badge.svg)

A REST API for a food-delivery service, built with **Python, Flask and SQLite**.
Customers place orders from restaurants; the API stores them in a relational
database and answers questions about them with SQL: order history, revenue,
rankings, average order value and delivery times.

## Tech stack

- **Python 3 / Flask**: REST API
- **SQLite**: relational database (customers, restaurants, menu items, orders, order items)
- **SQL**: multi-table JOINs, GROUP BY aggregations, CTEs and transactional updates
- **pytest**: unit and integration tests
- **GitHub Actions**: runs the test suite on every push

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000/restaurants

Starting the app rebuilds `orders.db` from `schema.sql` and `seed.sql`, so you always begin with the same sample data.

## Endpoints

| Method | Path | What it does |
|---|---|---|
| GET | /restaurants?area=Paddington | List restaurants, optionally filtered by area |
| POST | /orders | Place an order (customer, restaurant and items) |
| GET | /orders/{id} | One order with its items and total |
| PATCH | /orders/{id}/status | Update an order's status (records the delivery time when set to `delivered`) |
| GET | /customers/{id}/orders | A customer's orders, newest first |
| GET | /stats/top-restaurants?limit=3 | Restaurants ranked by number of orders |
| GET | /stats/revenue | Revenue per restaurant from delivered orders |
| GET | /stats/average_order_value | Average order value per restaurant |
| GET | /orders/deliver-time | Creation and delivery time of each order |

### Example: place an order

```bash
curl -X POST http://127.0.0.1:5000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_id": 1, "restaurant_id": 2, "items": [{"menu_item_id": 3, "quantity": 2}]}'
```

Response (`201 Created`):

```json
{"order_id": 6}
```

## Database

| Table | Holds |
|---|---|
| `customers` | name, email |
| `restaurants` | name, cuisine, area |
| `menu_items` | each restaurant's dishes and prices (in pence) |
| `orders` | who ordered from where, status, `created_at`, `delivered_at` |
| `order_items` | which menu items each order contains, and how many |

The full schema is in `schema.sql`.

## Test it

```bash
pytest -v
```

The suite includes unit tests for each query and endpoint, and an integration
test that follows one order through its whole lifecycle: placing it, fetching
it, moving it through every status, and checking that revenue and delivery
time update.
