"""Real engine integration tests plus pure helper tests."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
import unittest

from week4.benchmark import percentile
from week4.reservations import (STRATEGIES, connect, initialize, lock_error, new_run,
                                reserve, snapshot, validate)


class Helpers(unittest.TestCase):
    def test_percentile(self):
        self.assertEqual(percentile([100, 1, 2, 3], 95), 100)

    def test_lock_classification(self):
        self.assertTrue(lock_error(Exception("40001", "(1205)")))
        self.assertTrue(lock_error(Exception("HYT00", "(1222)")))
        self.assertFalse(lock_error(Exception("08001", "connection failure")))

    def test_conservation(self):
        validate({1: 3}, {1: 1}, [(0, 1, 2, "Reserved")])
        with self.assertRaises(AssertionError):
            validate({1: 3}, {1: 0}, [(0, 1, 2, "Reserved")])
        with self.assertRaises(AssertionError):
            validate({1: 3}, {1: 3}, [(0, 1, 2, "Pending")])


@unittest.skipUnless(os.environ.get("WEEK4_SQL_CONNECTION_STRING") or
                     os.environ.get("WEEK4_AZURE_SQL_SERVER"), "SQL engine not configured")
class SQLIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize()

    def run_order(self, run_id, order_id, strategy, **kwargs):
        with closing(connect()) as db:
            return reserve(db, run_id, order_id, strategy, **kwargs)

    def test_last_unit(self):
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                run_id = new_run({1: 1}, [(1, 1)] * 2)
                with ThreadPoolExecutor(2) as pool:
                    results = list(pool.map(lambda i: self.run_order(run_id, i, strategy), range(2)))
                self.assertCountEqual([r.status for r in results], ["Reserved", "OutOfStock"])
                self.assertEqual(snapshot(run_id)[0], {1: 0})
                validate({1: 1}, *snapshot(run_id))

    def test_concurrent_replay(self):
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                run_id = new_run({1: 5}, [(1, 2)])
                with ThreadPoolExecutor(4) as pool:
                    results = list(pool.map(lambda _: self.run_order(run_id, 0, strategy), range(4)))
                self.assertEqual([r.status for r in results], ["Reserved"] * 4)
                self.assertEqual(sum(r.replayed for r in results), 3)
                self.assertEqual(snapshot(run_id)[0], {1: 3})
                validate({1: 5}, *snapshot(run_id))

    def test_rollback(self):
        for strategy in STRATEGIES:
            with self.subTest(strategy=strategy):
                run_id = new_run({1: 3}, [(1, 2)])

                def fail():
                    raise RuntimeError("simulated failure between writes")

                with self.assertRaisesRegex(RuntimeError, "simulated failure"):
                    self.run_order(run_id, 0, strategy, after_stock=fail)
                stocks, rows = snapshot(run_id)
                self.assertEqual(stocks, {1: 3})
                self.assertEqual(rows[0][3], "Pending")
                self.assertEqual(self.run_order(run_id, 0, strategy).status, "Reserved")
                self.assertEqual(snapshot(run_id)[0], {1: 1})

    def test_deterministic_stale_version(self):
        # Force a real intervening write from a second connection after the
        # optimistic read. RCSI lets the first session read without a stock lock.
        run_id = new_run({1: 2}, [(1, 1)])

        def after_read(attempt):
            if attempt == 1:
                with closing(connect()) as other:
                    other.execute(
                        "UPDATE dbo.Week4Inventory SET stock=stock "
                        "WHERE run_id=CAST(? AS varchar(36)) AND product_id=1", run_id)
                    other.commit()

        result = self.run_order(run_id, 0, "optimistic", after_read=after_read)
        self.assertEqual(result.status, "Reserved")
        self.assertEqual(result.conflicts, 1)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(snapshot(run_id)[0], {1: 1})
        validate({1: 2}, *snapshot(run_id))



if __name__ == "__main__":
    unittest.main()
