"""Isolated SQL reservation experiment; compatible with SQL Server and Azure SQL."""
from contextlib import closing
from dataclasses import dataclass
import os
import random
import re
import time
from uuid import uuid4

STRATEGIES = ("atomic", "optimistic", "pessimistic")
DDL = """
IF OBJECT_ID('dbo.Week4Inventory', 'U') IS NULL
CREATE TABLE dbo.Week4Inventory (
    run_id varchar(36) NOT NULL,
    product_id int NOT NULL,
    stock bigint NOT NULL CHECK (stock >= 0),
    version rowversion NOT NULL,
    PRIMARY KEY (run_id, product_id)
);
IF OBJECT_ID('dbo.Week4Orders', 'U') IS NULL
CREATE TABLE dbo.Week4Orders (
    run_id varchar(36) NOT NULL,
    order_id int NOT NULL,
    product_id int NOT NULL,
    quantity bigint NOT NULL CHECK (quantity > 0),
    status varchar(12) NOT NULL CHECK (status IN ('Pending','Reserved','OutOfStock')),
    PRIMARY KEY (run_id, order_id),
    FOREIGN KEY (run_id, product_id) REFERENCES dbo.Week4Inventory(run_id, product_id)
);
"""


@dataclass(frozen=True)
class Result:
    status: str
    attempts: int
    conflicts: int
    lock_errors: int
    replayed: bool = False


class Conflict(Exception):
    """The optimistic read became stale; repeat the entire transaction."""


class RetryExhausted(Exception):
    """No terminal outcome was committed by this invocation."""


def connect():
    import pyodbc
    azure_server = os.environ.get("WEEK4_AZURE_SQL_SERVER")
    if azure_server:
        if os.environ.get("WEEK4_SQL_CONNECTION_STRING"):
            raise ValueError("Choose exactly one SQL connection mode")
        from week4.azure_auth import connection_string, access_token_attribute
        connection = pyodbc.connect(connection_string(azure_server),
                                    attrs_before=access_token_attribute(), autocommit=False, timeout=30)
    else:
        connection = pyodbc.connect(os.environ["WEEK4_SQL_CONNECTION_STRING"], autocommit=False, timeout=15)
    try:
        cur = connection.cursor()
        name, engine = cur.execute("SELECT DB_NAME(), CAST(SERVERPROPERTY('EngineEdition') AS int)").fetchone()
        if name.lower() != "week4_lab":
            raise ValueError("Use a dedicated database named week4_lab")
        if azure_server and engine != 5:
            raise ValueError("Azure mode requires Azure SQL Database (EngineEdition 5)")
        cur.execute("SET XACT_ABORT ON; SET LOCK_TIMEOUT 5000; SET TRANSACTION ISOLATION LEVEL READ COMMITTED; SET NOCOUNT OFF;")
        connection.commit()
        return connection
    except Exception:
        connection.close()
        raise


def initialize():
    with closing(connect()) as db:
        if os.environ.get("WEEK4_AZURE_SQL_SERVER"):
            rcsi = db.execute("SELECT is_read_committed_snapshot_on FROM sys.databases WHERE database_id=DB_ID()").fetchone()[0]
            if not rcsi:
                raise ValueError("Enable READ_COMMITTED_SNAPSHOT on the dedicated lab database before comparing workloads")
        db.execute(DDL)
        db.commit()


def new_run(stocks, orders):
    """stocks: product->stock; orders: list of (product, quantity)."""
    run_id = str(uuid4())
    with closing(connect()) as db:
        cur = db.cursor()
        cur.executemany("INSERT INTO dbo.Week4Inventory (run_id,product_id,stock) VALUES (?,?,?)",
                        [(run_id, product, stock) for product, stock in stocks.items()])
        cur.executemany("INSERT INTO dbo.Week4Orders VALUES (?,?,?,?,'Pending')",
                        [(run_id, i, product, quantity) for i, (product, quantity) in enumerate(orders)])
        db.commit()
    return run_id


def lock_error(error):
    # Retry only known transaction/lock conflicts. Never blindly retry network
    # or uncertain commit failures; a later explicit replay can read the outcome.
    return bool(re.search(r"\((?:1205|1222)\)", str(error))) or (
        bool(error.args) and error.args[0] == "40001"
    )


def reserve(db, run_id, order_id, strategy, *, max_attempts=30,
            after_read=None, after_stock=None):
    if strategy not in STRATEGIES or max_attempts < 1:
        raise ValueError("Invalid strategy or retry limit")
    conflicts = lock_errors = 0
    for attempt in range(1, max_attempts + 1):
        try:
            cur = db.cursor()
            # Serialize replays of the same order, independent of stock strategy.
            order = cur.execute(
                """SELECT product_id, quantity, status FROM dbo.Week4Orders
                   WITH (UPDLOCK, ROWLOCK, FORCESEEK) WHERE run_id=CAST(? AS varchar(36)) AND order_id=?""",
                run_id, order_id,
            ).fetchone()
            if order is None:
                raise ValueError("Unknown order")
            product, quantity, previous = order
            if previous != "Pending":
                db.commit()
                return Result(previous, attempt, conflicts, lock_errors, True)
            if strategy == "atomic":
                cur.execute("""UPDATE dbo.Week4Inventory SET stock=stock-?
                               WHERE run_id=CAST(? AS varchar(36)) AND product_id=? AND stock>=?""",
                            quantity, run_id, product, quantity)
                changed = cur.rowcount
            else:
                hint = " WITH (UPDLOCK, ROWLOCK, FORCESEEK)" if strategy == "pessimistic" else ""
                row = cur.execute(
                    "SELECT stock, version FROM dbo.Week4Inventory" + hint +
                    " WHERE run_id=CAST(? AS varchar(36)) AND product_id=?", run_id, product,
                ).fetchone()
                if row is None:
                    raise ValueError("Missing inventory")
                stock, version = row
                if after_read:
                    after_read(attempt)
                if stock < quantity:
                    changed = 0
                elif strategy == "optimistic":
                    cur.execute("""UPDATE dbo.Week4Inventory SET stock=stock-?
                                   WHERE run_id=CAST(? AS varchar(36)) AND product_id=? AND version=? AND stock>=?""",
                                quantity, run_id, product, bytes(version), quantity)
                    changed = cur.rowcount
                    if changed == 0:
                        raise Conflict()
                else:
                    cur.execute("""UPDATE dbo.Week4Inventory SET stock=stock-?
                                   WHERE run_id=CAST(? AS varchar(36)) AND product_id=? AND stock>=?""",
                                quantity, run_id, product, quantity)
                    changed = cur.rowcount
                    if changed != 1:
                        raise RuntimeError("Locked inventory unexpectedly changed")
            if changed not in (0, 1):
                raise RuntimeError("Unexpected update count")
            if after_stock:
                after_stock()
            status = "Reserved" if changed == 1 else "OutOfStock"
            cur.execute("UPDATE dbo.Week4Orders SET status=? WHERE run_id=CAST(? AS varchar(36)) AND order_id=?",
                        status, run_id, order_id)
            if cur.rowcount != 1:
                raise RuntimeError("Order update failed")
            db.commit()
            return Result(status, attempt, conflicts, lock_errors)
        except Exception as error:
            db.rollback()
            if isinstance(error, Conflict):
                conflicts += 1
            elif lock_error(error):
                lock_errors += 1
            else:
                raise
            if attempt < max_attempts:
                time.sleep(min(0.1, 0.002 * 2 ** min(attempt, 6)) * random.uniform(0.5, 1.5))
    raise RetryExhausted(f"Retry limit reached: conflicts={conflicts}, lock_errors={lock_errors}")


def snapshot(run_id):
    with closing(connect()) as db:
        cur = db.cursor()
        stocks = dict((row[0], row[1]) for row in cur.execute(
            "SELECT product_id,stock FROM dbo.Week4Inventory WHERE run_id=CAST(? AS varchar(36))", run_id))
        orders = [tuple(row) for row in cur.execute(
            "SELECT order_id,product_id,quantity,status FROM dbo.Week4Orders WHERE run_id=CAST(? AS varchar(36))", run_id)]
    return stocks, orders


def validate(stocks_before, stocks_after, orders):
    """Conservation across every SKU plus terminal outcomes."""
    reserved = dict.fromkeys(stocks_before, 0)
    if stocks_after.keys() != stocks_before.keys():
        raise AssertionError("Unexpected product set")
    for _, product, quantity, status in orders:
        if status not in ("Reserved", "OutOfStock"):
            raise AssertionError("Unfinished order")
        if status == "Reserved":
            reserved[product] += quantity
    for product, stock in stocks_after.items():
        if stock < 0 or stock + reserved[product] != stocks_before[product]:
            raise AssertionError("Stock conservation violated")
