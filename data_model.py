"""Deterministic, entirely fictional shipping data. No employer data."""

from pathlib import Path
import datetime as dt
import random
import sqlite3

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "shipping.sqlite3"
SCHEMA = """
CREATE TABLE ports (port_id INTEGER PRIMARY KEY, name TEXT, country TEXT, region TEXT);
CREATE TABLE routes (route_id INTEGER PRIMARY KEY, origin_port_id INTEGER REFERENCES ports,
 destination_port_id INTEGER REFERENCES ports, trade_lane TEXT);
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, account_label TEXT, segment TEXT);
CREATE TABLE shipments (shipment_id INTEGER PRIMARY KEY, route_id INTEGER REFERENCES routes,
 customer_id INTEGER REFERENCES customers, booked_on TEXT, promised_on TEXT, delivered_on TEXT,
 containers_teu INTEGER, revenue_usd INTEGER, cost_usd INTEGER, status TEXT);
CREATE TABLE internal_notes (note TEXT);
"""
PUBLIC_SCHEMA = """
ports(port_id INTEGER, name TEXT, country TEXT, region TEXT)
routes(route_id INTEGER, origin_port_id INTEGER, destination_port_id INTEGER, trade_lane TEXT)
customers(customer_id INTEGER, account_label TEXT, segment TEXT)
shipments(shipment_id INTEGER, route_id INTEGER, customer_id INTEGER, booked_on TEXT,
 promised_on TEXT, delivered_on TEXT, containers_teu INTEGER, revenue_usd INTEGER,
 cost_usd INTEGER, status TEXT)
Foreign keys: shipments.route_id=routes.route_id; shipments.customer_id=customers.customer_id;
routes.origin_port_id=ports.port_id; routes.destination_port_id=ports.port_id.
Date strings are ISO YYYY-MM-DD. Money is whole USD. Status: delivered, in_transit, cancelled.
Dataset covers bookings in 2025. Reporting revenue and profit include delivered shipments only.
On-time rate denominator: delivered shipments; on time means delivered_on <= promised_on.
Margin: SUM(revenue_usd-cost_usd)*100.0/SUM(revenue_usd), delivered shipments only.
"""


def create_database(path=DB_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    rng = random.Random(20261103)
    con = sqlite3.connect(path)
    try:
        con.executescript(SCHEMA)
        con.executemany(
            "INSERT INTO ports VALUES (?,?,?,?)",
            [
                (1, "Charleston", "United States", "North America"),
                (2, "Savannah", "United States", "North America"),
                (3, "Rotterdam", "Netherlands", "Europe"),
                (4, "Antwerp", "Belgium", "Europe"),
                (5, "Singapore", "Singapore", "Asia"),
                (6, "Busan", "South Korea", "Asia"),
            ],
        )
        con.executemany(
            "INSERT INTO routes VALUES (?,?,?,?)",
            [
                (1, 1, 3, "Transatlantic"),
                (2, 2, 4, "Transatlantic"),
                (3, 1, 5, "Asia–US"),
                (4, 2, 6, "Asia–US"),
                (5, 3, 5, "Asia–Europe"),
                (6, 4, 6, "Asia–Europe"),
            ],
        )
        con.executemany(
            "INSERT INTO customers VALUES (?,?,?)",
            [
                (i, f"Account {i:02}", ["Retail", "Manufacturing", "Agriculture"][i % 3])
                for i in range(1, 19)
            ],
        )
        rows = []
        for i in range(1, 2401):
            booked = dt.date(2025, 1, 1) + dt.timedelta(days=rng.randrange(365))
            route = rng.randrange(1, 7)
            teu = rng.randrange(1, 13)
            seasonal = 1.16 if booked.month >= 9 else 1
            revenue = round(teu * (1100 + route * 180) * seasonal * rng.uniform(0.82, 1.2))
            cost = round(revenue * rng.uniform(0.62, 1.03))
            promised = booked + dt.timedelta(days=16 + route * 3)
            status = rng.choices(["delivered", "in_transit", "cancelled"], [0.88, 0.08, 0.04])[0]
            delivered = promised + dt.timedelta(
                days=rng.choices([-2, -1, 0, 2, 5, 10], [1, 2, 5, 2, 1, 1])[0]
            )
            rows.append(
                (
                    i,
                    route,
                    rng.randrange(1, 19),
                    booked.isoformat(),
                    promised.isoformat(),
                    delivered.isoformat() if status == "delivered" else None,
                    teu,
                    revenue,
                    cost,
                    status,
                )
            )
        con.executemany("INSERT INTO shipments VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        con.execute(
            "INSERT INTO internal_notes VALUES ('Synthetic private table: not in the analytics allowlist')"
        )
        con.commit()
    finally:
        con.close()
    return path


if __name__ == "__main__":
    print(create_database())
