"""Loopback HTTP tests with disposable databases and real worker processes."""
import json
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class LocalAPI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("main.py", "worker.py"):
            shutil.copy(Path(__file__).with_name(name), self.root)
        self.db = self.root / "orders-dev.db"
        self.start()

    def start(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.url = f"http://127.0.0.1:{sock.getsockname()[1]}"
            self.server = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "main:app", "--fd", str(sock.fileno()),
                 "--log-level", "critical"], cwd=self.root, pass_fds=(sock.fileno(),)
            )
        self.addCleanup(self.stop)
        for _ in range(100):
            try:
                self.api("/openapi.json")
                return
            except URLError:
                time.sleep(0.05)
        self.fail("API did not start")

    def stop(self):
        self.server.terminate()
        self.server.wait(timeout=5)

    def api(self, path, body=None, code=200, key=None):
        headers = {"Content-Type": "application/json"}
        if key is not None:
            headers["Idempotency-Key"] = key
        request = Request(self.url + path, json.dumps(body).encode() if body else None, headers)
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            result = response.read() if code == 500 else json.load(response)
            self.assertEqual(response.status, code, result)
            return result

    def event(self, eid, delta, code=200):
        return self.api("/inventory/events", dict(event_id=eid, product_id="P", delta=delta), code)

    def order(self, qty=1, key=None, code=202):
        return self.api("/orders", dict(product_id="P", quantity=qty), code, key)

    def worker(self, oid):
        return subprocess.check_output(
            [sys.executable, "worker.py", "--order-id", oid], cwd=self.root, text=True, stderr=subprocess.PIPE
        ).strip().split()[-1]

    def stock(self):
        return self.api("/inventory/P")["stock"]

    def sql(self, query):
        with closing(sqlite3.connect(self.db)) as db, db:
            return db.execute(query).fetchall()

    def test_inventory(self):
        self.event("bad", -1, 409)
        self.api("/inventory/P", code=404)
        self.event("in", 5)
        self.event("out", -2)
        self.event("bad", -1, 409)
        self.event("in", 6, 409)
        self.event("overflow", 2**63 - 1, 409)
        self.assertEqual(self.event("in", 5)["stock"], 5)
        self.assertEqual(self.stock(), 3)

    def test_validation(self):
        self.order(code=404)
        self.event("in", 1)
        for value in (0, -1, True, 1.1, "1", 2**63):
            self.order(value, code=422)
        for value in (0, False, "3", 2**63):
            self.event("invalid", value, 422)
        self.api("/orders", dict(product_id="  ", quantity=1), 422)
        self.event("  ", 2, 422)
        self.assertEqual(self.sql("SELECT * FROM orders"), [])
        self.assertEqual(self.stock(), 1)

    def test_restart_and_replay(self):
        self.event("in", 4)
        order = self.order(2, "key")
        oid = order["order_id"]
        self.assertEqual(self.api("/orders/" + oid)["status"], "Pending")
        self.stop()
        self.start()
        self.assertEqual(self.order(2, "key"), order)
        self.order(1, "key", 409)
        self.assertEqual(self.sql("SELECT * FROM outbox"), [(oid, "OrderSubmitted")])
        self.assertEqual(self.worker(oid), "Reserved")
        self.assertEqual(self.worker(oid), "Reserved")
        self.assertEqual(self.order(2, "key")["status"], "Reserved")
        self.event("in", 4)
        rejected = self.order(3)["order_id"]
        self.assertEqual(self.worker(rejected), "OutOfStock")
        self.assertEqual(self.stock(), 2)
        self.event("more", 5)
        self.assertEqual(self.worker(rejected), "OutOfStock")
        self.assertEqual(self.stock(), 7)

    def test_duplicate_requests(self):
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda _: self.event("same", 3), range(4)))
            orders = list(pool.map(lambda _: self.order(key="same"), range(4)))
        self.assertEqual(self.stock(), 3)
        self.assertEqual(len({o["order_id"] for o in orders}), 1)
        self.assertEqual(self.sql("SELECT count(*) FROM outbox"), [(1,)])

    def test_last_unit(self):
        self.event("in", 1)
        ids = [self.order()["order_id"] for _ in range(2)]
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(self.worker, ids), ["Reserved", "OutOfStock"])
        self.assertEqual(self.stock(), 0)

    def test_rollback(self):
        self.event("in", 2)
        self.sql("CREATE TRIGGER fail BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT,'test'); END")
        self.order(key="k", code=500)
        self.assertEqual(self.sql("SELECT * FROM orders"), [])
        self.sql("DROP TRIGGER fail")
        oid = self.order(key="k")["order_id"]
        self.sql("CREATE TRIGGER fail BEFORE UPDATE ON orders BEGIN SELECT RAISE(ABORT,'test'); END")
        with self.assertRaises(subprocess.CalledProcessError):
            self.worker(oid)
        self.assertEqual(self.stock(), 2)
        self.assertEqual(self.api("/orders/" + oid)["status"], "Pending")
        self.sql("DROP TRIGGER fail")
        self.assertEqual(self.worker(oid), "Reserved")
        self.assertEqual(self.stock(), 1)


def demo():
    run = LocalAPI()
    try:
        run.setUp()
        print(run.event("delivery", 1))
        for _ in range(2):
            order = run.order()
            print(order)
            oid = order["order_id"]
            run.worker(oid)
            print(run.api("/orders/" + oid), "remaining", run.stock())
    finally:
        run.doCleanups()


if __name__ == "__main__":
    demo()
