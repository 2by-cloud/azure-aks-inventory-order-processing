import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

db_path = Path(__file__).with_name("orders-dev.db")


def process_order(db, order_id):
    with db:
        # Take SQLite's write lock before reading the order status.
        db.execute("BEGIN IMMEDIATE")
        order = db.execute(
            """
            SELECT orders.product_id, orders.quantity, orders.status
            FROM orders JOIN outbox ON outbox.order_id = orders.id
            WHERE orders.id = ? AND outbox.event_type = 'OrderSubmitted'
            """,
            (order_id,),
        ).fetchone()

        if order is None:
            raise ValueError(f"No order event found for {order_id}")

        product_id, quantity, status = order
        if status != "Pending":
            return status
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("Invalid stored order quantity")

        if db.execute(
            "SELECT 1 FROM inventory WHERE product_id = ?", (product_id,)
        ).fetchone() is None:
            raise ValueError(f"No inventory record for {product_id}")

        reservation = db.execute(
            """
            UPDATE inventory SET stock = stock - ?
            WHERE product_id = ? AND stock >= ?
            """,
            (quantity, product_id, quantity),
        )
        status = "Reserved" if reservation.rowcount == 1 else "OutOfStock"
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        return status


def main():
    parser = argparse.ArgumentParser(description="Process a local SQLite order")
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--seed-demo-stock", action="store_true")
    actions.add_argument("--order-id")
    args = parser.parse_args()

    try:
        # Open the database created by the API without creating an empty file.
        with closing(sqlite3.connect(f"{db_path.as_uri()}?mode=rw", uri=True)) as db:
            with db:
                db.execute("""
                    CREATE TABLE IF NOT EXISTS inventory (
                        product_id TEXT PRIMARY KEY,
                        stock INTEGER NOT NULL CHECK (stock >= 0)
                    )
                """)
                if args.seed_demo_stock:
                    db.execute("""
                        INSERT INTO inventory (product_id, stock) VALUES ('P-001', 1)
                        ON CONFLICT (product_id) DO NOTHING
                    """)
                    stock, = db.execute(
                        "SELECT stock FROM inventory WHERE product_id = 'P-001'"
                    ).fetchone()
                    print(f"P-001 stock: {stock}")
                    return

            print(f"{args.order_id}: {process_order(db, args.order_id)}")
    except (sqlite3.Error, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
