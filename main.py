import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI()
db_path = Path(__file__).with_name("orders-dev.db")


class OrderRequest(BaseModel):
    product_id: str = Field(min_length=1)
    quantity: int = Field(gt=0)


with closing(sqlite3.connect(db_path)) as db, db:
    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS outbox (
            order_id TEXT PRIMARY KEY REFERENCES orders(id),
            event_type TEXT NOT NULL
        )
    """)


@app.post("/orders", status_code=status.HTTP_202_ACCEPTED)
def create_order(order: OrderRequest):
    order_id = str(uuid4())

    with closing(sqlite3.connect(db_path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            db.execute(
                "INSERT INTO orders VALUES (?, ?, ?, 'Pending')",
                (order_id, order.product_id, order.quantity),
            )
            db.execute(
                "INSERT INTO outbox VALUES (?, 'OrderSubmitted')",
                (order_id,),
            )

    return {"order_id": order_id, "status": "Pending"}


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    with closing(sqlite3.connect(db_path)) as db:
        db.row_factory = sqlite3.Row
        order = db.execute(
            "SELECT id AS order_id, product_id, quantity, status FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return dict(order)
