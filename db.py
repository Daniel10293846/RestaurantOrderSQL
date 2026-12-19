"""Database helpers: open a connection and create/seed the database."""
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent


def get_connection(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row          # rows behave like dicts: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite needs this to enforce REFERENCES
    return conn


def init_db(db_path, seed=True):
    conn = get_connection(db_path)
    conn.executescript((HERE / "schema.sql").read_text())
    if seed:
        conn.executescript((HERE / "seed.sql").read_text())
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db("orders.db")
    print("Created orders.db with sample data.")
