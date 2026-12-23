"""Reproducible, synthetic reservation-only benchmark; emits JSON."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import math
import platform
import threading
import time
from collections import Counter
from week4.reservations import STRATEGIES, connect, initialize, new_run, reserve, snapshot, validate


def percentile(values, p):
    values = sorted(values)
    return values[max(0, math.ceil(len(values) * p / 100) - 1)]


def trial(strategy, scenario, count, workers):
    if scenario == "last_item":
        stocks = {1: 1}
        orders = [(1, 1)] * count
    elif scenario == "hot_sku":
        stocks = {1: max(1, count * 2 // 5)}
        orders = [(1, 1)] * count
    else:
        stocks = {i: count for i in range(1, 11)}
        orders = [(i % 10 + 1, 1) for i in range(count)]
    run_id = new_run(stocks, orders)
    gate = threading.Event()

    def task(order_id):
        gate.wait()
        start = time.perf_counter()
        with closing(connect()) as db:
            result = reserve(db, run_id, order_id, strategy)
        return result, (time.perf_counter() - start) * 1000

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(task, i) for i in range(count)]
        start = time.perf_counter()
        gate.set()
        outcomes = [future.result() for future in futures]
        elapsed = time.perf_counter() - start
    stock_after, persisted = snapshot(run_id)
    validate(stocks, stock_after, persisted)
    result_counts = Counter(result.status for result, _ in outcomes)
    expected_reserved = count if scenario == "distributed" else min(count, stocks[1])
    if len(persisted) != count or result_counts["Reserved"] != expected_reserved:
        raise AssertionError("Unexpected terminal outcome totals")
    if Counter(row[3] for row in persisted) != result_counts:
        raise AssertionError("Worker results differ from persisted outcomes")
    latency = [ms for _, ms in outcomes]
    return dict(strategy=strategy, scenario=scenario, orders=count, workers=workers,
                initial_stock=sum(stocks.values()), remaining_stock=sum(stock_after.values()),
                outcomes=dict(result_counts), conflicts=sum(r.conflicts for r, _ in outcomes),
                lock_errors=sum(r.lock_errors for r, _ in outcomes),
                retries=sum(r.attempts - 1 for r, _ in outcomes),
                seconds=round(elapsed, 4), throughput=round(count / elapsed, 2),
                p50_ms=round(percentile(latency, 50), 2), p95_ms=round(percentile(latency, 95), 2),
                p99_ms=round(percentile(latency, 99), 2), integrity="passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=int, default=100)
    parser.add_argument("--workers", type=int, default=100)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if not (1 <= args.workers <= args.orders <= 1000 and 1 <= args.repeats <= 10):
        parser.error("Use 1 <= workers <= orders <= 1000 and repeats between 1 and 10")
    initialize()
    with closing(connect()) as db:
        version = db.execute("SELECT CAST(SERVERPROPERTY('ProductVersion') AS varchar(128)), "
                             "CAST(SERVERPROPERTY('Edition') AS varchar(128)), "
                             "CAST(SERVERPROPERTY('EngineEdition') AS int), "
                             "CAST(DATABASEPROPERTYEX(DB_NAME(), 'ServiceObjective') AS varchar(128))").fetchone()
        rcsi = db.execute("SELECT is_read_committed_snapshot_on FROM sys.databases WHERE database_id=DB_ID()").fetchone()[0]
    print(json.dumps({"environment": {"engine_version": version[0], "edition": version[1],
                       "engine_edition": version[2], "service_objective": version[3],
                       "read_committed_snapshot": bool(rcsi), "python": platform.python_version(),
                       "platform": platform.platform()}, "configuration": vars(args)}), flush=True)
    for scenario in ("last_item", "hot_sku", "distributed"):
        for repeat in range(args.repeats):
            # Rotate strategy order to reduce systematic warm-up bias.
            for strategy in STRATEGIES[repeat % 3:] + STRATEGIES[:repeat % 3]:
                print(json.dumps({"repeat": repeat + 1, **trial(strategy, scenario, args.orders, args.workers)}), flush=True)


if __name__ == "__main__":
    main()
