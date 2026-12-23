# ADR 0005 — SQL reservation concurrency

**Status:** Proposed (SQL Server lab validated; Azure SQL validation pending)

## Context

ADR 0002 uses a conditional update and persists each order outcome in the same transaction. SQLite currently serializes writers with BEGIN IMMEDIATE. That is not equivalent to Azure SQL concurrency, so a separate experiment is needed.

## Options

- **Atomic conditional update:** one stock decrement with a stock >= quantity predicate. Simple baseline; does not detect every intervening version change, but protects the stock invariant.
- **Optimistic concurrency:** read stock and rowversion; update only if the version still matches and the stock is sufficient. A stale version triggers a bounded whole-transaction retry.
- **Pessimistic concurrency:** read with UPDLOCK and hold the update lock until commit; check then decrement. Competing transactions wait rather than retrying stale versions. Lock hints do not guarantee row-only locking or prevent deadlocks.

All three serialize duplicate processing of the same order, persist the result and stock change atomically, and use bounded backoff for known deadlock/lock timeout errors. A retry limit is an operational failure, not an out-of-stock decision.

## Decision

Keep the atomic conditional update as the provisional default for a single-SKU order. The SQL Server lab compared all three strategies: the atomic update gave the highest median reservation throughput under the tested workloads, all strategies preserved stock, and optimistic concurrency incurred more retries. Keep the final Azure deployment choice open until testing on the intended Azure SQL tier. More complex multi-line reservations are outside this experiment. Do not select a performance winner from SQLite measurements.

## Trade-offs

Optimistic concurrency can waste work at high conflict rates. Pessimistic concurrency can increase waiting and deadlock risk; keep transactions short and use a consistent lock order. The atomic approach is simpler for this particular invariant but does not automatically solve multi-record business rules.

## Validation

See [Week 4 lab](../week-4.md). The Azure SQL service tier, actual network latency, resource limits and cloud workload are to be evaluated when Azure access and the deployment budget are available.
