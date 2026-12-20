# Order API

A small REST API for a food-delivery service, built with Python, Flask and SQLite.
Customers place orders from restaurants; the API stores them in a relational
database and answers questions about them with SQL.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000/restaurants

## Test it

```bash
pytest -v
```

## Endpoints

| Method | Path | What it does |
|---|---|---|
| GET | /restaurants?area=Paddington | List restaurants, optionally by area |
| POST | /orders | Place an order |
| GET | /orders/{id} | One order with items and total |
| GET | /customers/{id}/orders | A customer's orders, newest first |
| GET | /stats/top-restaurants?limit=3 | Restaurants ranked by order count |
| GET | /stats/revenue | Delivered revenue per restaurant |
| PATCH | /orders/{id}/status | Update an order's status |
| GET | /stats/average-order-value | Average order value per restaurant |
