import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

app = FastAPI()
db_path = Path(__file__).with_name("orders-dev.db")


MAX_STOCK = 2**63 - 1
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: Identifier
    quantity: int = Field(strict=True, gt=0, le=MAX_STOCK)


class InventoryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: Identifier
    product_id: Identifier
    delta: int = Field(strict=True, ge=-MAX_STOCK, le=MAX_STOCK)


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
    db.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            product_id TEXT PRIMARY KEY,
            stock INTEGER NOT NULL CHECK (stock >= 0)
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS inventory_events (
            event_id TEXT PRIMARY KEY,
            product_id TEXT NOT NULL,
            delta INTEGER NOT NULL,
            resulting_stock INTEGER
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS order_keys (
            request_key TEXT PRIMARY KEY,
            order_id TEXT UNIQUE NOT NULL REFERENCES orders(id)
        )
    """)


@app.get("/inventory/{product_id}")
def get_inventory(product_id: Identifier):
    with closing(sqlite3.connect(db_path)) as db:
        row = db.execute(
            "SELECT stock FROM inventory WHERE product_id = ?", (product_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Product not found")
    return {"product_id": product_id, "stock": row[0]}


@app.post("/inventory/events")
def update_inventory(event: InventoryEvent):
    if event.delta == 0:
        raise HTTPException(422, "Delta must be nonzero")
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT product_id, delta, resulting_stock FROM inventory_events WHERE event_id = ?",
            (event.event_id,),
        ).fetchone()
        if previous:
            if previous[:2] != (event.product_id, event.delta):
                raise HTTPException(409, "Event ID already used for different data")
            stock = previous[2]
        else:
            row = db.execute(
                "SELECT stock FROM inventory WHERE product_id = ?", (event.product_id,)
            ).fetchone()
            # Check bounds in Python before SQLite can promote overflow to REAL.
            stock = (row[0] if row else 0) + event.delta
            if 0 <= stock <= MAX_STOCK:
                db.execute(
                    """INSERT INTO inventory VALUES (?, ?)
                       ON CONFLICT(product_id) DO UPDATE SET stock = excluded.stock""",
                    (event.product_id, stock),
                )
            else:
                stock = None
            db.execute(
                "INSERT INTO inventory_events VALUES (?, ?, ?, ?)",
                (event.event_id, event.product_id, event.delta, stock),
            )

    # Commit rejected receipts too, so a replay after restocking stays rejected.
    if stock is None:
        raise HTTPException(409, "Stock would be outside the allowed range")
    return {"event_id": event.event_id, "product_id": event.product_id, "stock": stock}


@app.post("/orders", status_code=status.HTTP_202_ACCEPTED)
def create_order(
    order: OrderRequest,
    idempotency_key: Annotated[Identifier | None, Header()] = None,
):
    order_id = str(uuid4())

    with closing(sqlite3.connect(db_path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            db.execute("BEGIN IMMEDIATE")
            if idempotency_key is not None:
                prior = db.execute(
                    """SELECT id, product_id, quantity, status FROM orders
                       JOIN order_keys ON orders.id = order_keys.order_id
                       WHERE request_key = ?""",
                    (idempotency_key,),
                ).fetchone()
                if prior:
                    if prior[1:3] != (order.product_id, order.quantity):
                        raise HTTPException(409, "Idempotency key already used for different data")
                    return {"order_id": prior[0], "status": prior[3]}
            if not db.execute(
                "SELECT 1 FROM inventory WHERE product_id = ?", (order.product_id,)
            ).fetchone():
                raise HTTPException(404, "Product not found")
            db.execute(
                "INSERT INTO orders VALUES (?, ?, ?, 'Pending')",
                (order_id, order.product_id, order.quantity),
            )
            db.execute(
                "INSERT INTO outbox VALUES (?, 'OrderSubmitted')",
                (order_id,),
            )

            if idempotency_key is not None:
                db.execute("INSERT INTO order_keys VALUES (?, ?)", (idempotency_key, order_id))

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
