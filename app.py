"""A small REST API for food orders, built with Flask + SQLite.

Run it:   python app.py      then open http://127.0.0.1:5000/restaurants
"""
from flask import Flask, jsonify, request, g

import queries
from db import get_connection, init_db
from pow import ProofOfWork


def create_app(db_path="orders.db", require_pow=False, pow_difficulty=4):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path
    app.config["REQUIRE_POW"] = require_pow        # placing an order needs a solved challenge
    app.config["POW_DIFFICULTY"] = pow_difficulty  # minimum number of leading zero hex digits
    pow_checker = ProofOfWork()

    def conn():
        if "conn" not in g:
            g.conn = get_connection(app.config["DB_PATH"])
        return g.conn

    @app.teardown_appcontext
    def close_conn(_exc):
        c = g.pop("conn", None)
        if c is not None:
            c.close()

    # ---------- Restaurants and orders ----------

    @app.get("/restaurants")
    def restaurants():
        return jsonify(queries.list_restaurants(conn(), request.args.get("area")))

    @app.get("/pow/challenge")
    def pow_challenge():
        # Clients may pick a difficulty (handy for experiments), but orders reject anything below the minimum.
        difficulty = request.args.get("difficulty", app.config["POW_DIFFICULTY"], type=int)
        difficulty = max(1, min(difficulty, 6))
        return jsonify(pow_checker.create_challenge(difficulty))

    @app.get("/pow-demo")
    def pow_demo():
        return app.send_static_file("pow_demo.html")

    @app.post("/orders")
    def place_order():
        body = request.get_json(silent=True) or {}
        if app.config["REQUIRE_POW"]:
            ok, reason = pow_checker.verify(body.get("pow"), app.config["POW_DIFFICULTY"])
            if not ok:
                return jsonify(error=f"proof of work rejected: {reason}"), 403
        try:
            order_id = queries.create_order(
                conn(), body["customer_id"], body["restaurant_id"], body["items"]
            )
        except (KeyError, TypeError):
            return jsonify(error="need customer_id, restaurant_id and items"), 400
        return jsonify(order_id=order_id), 201

    @app.get("/orders/<int:order_id>")
    def order(order_id):
        result = queries.get_order(conn(), order_id)
        if result is None:
            return jsonify(error="order not found"), 404
        return jsonify(result)

    # ---------- Customer history, statistics and status updates ----------

    @app.get("/customers/<int:customer_id>/orders")
    def orders_for_customer(customer_id):
        return jsonify(queries.customer_orders(conn(), customer_id))

    @app.get("/stats/top-restaurants")
    def top():
        return jsonify(queries.top_restaurants(conn(), int(request.args.get("limit", 3))))

    @app.get("/stats/revenue")
    def revenue():
        return jsonify(queries.revenue_by_restaurant(conn()))

    @app.patch("/orders/<int:order_id>/status")
    def set_status(order_id):
        body = request.get_json(silent=True) or {}
        if "status" not in body:
            return jsonify(error="need status"), 400
        if not queries.update_status(conn(), order_id, body["status"]):
            return jsonify(error="order not found"), 404
        return jsonify(order_id=order_id, status=body["status"])

    @app.get("/stats/average_order_value")
    def average_order_value():
        return jsonify(queries.average_order_value(conn()))

    @app.get("/orders/deliver-time")
    def deliver_time():
        return jsonify(queries.deliver_time(conn()))

    return app


if __name__ == "__main__":
    init_db("orders.db")  # recreates the sample database each time you start
    create_app(require_pow=True).run(debug=True)  # orders need a solved challenge; try /pow-demo
