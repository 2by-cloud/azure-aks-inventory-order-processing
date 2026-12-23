# ADR 0005 — SQL reservation concurrency

**Status:** Proposed (SQL Server and Azure SQL Database lab validated; owner review pending)

## Context

ADR 0002 uses a conditional update and persists each order outcome in the same transaction. SQLite currently serializes writers with BEGIN IMMEDIATE. That is not equivalent to Azure SQL concurrency, so a separate experiment is needed.

## Options

- **Atomic conditional update:** one stock decrement with a stock >= quantity predicate. Simple baseline; does not detect every intervening version change, but protects the stock invariant.
- **Optimistic concurrency:** read stock and rowversion; update only if the version still matches and the stock is sufficient. A stale version triggers a bounded whole-transaction retry.
- **Pessimistic concurrency:** read with UPDLOCK and hold the update lock until commit; check then decrement. Competing transactions wait rather than retrying stale versions. Lock hints do not guarantee row-only locking or prevent deadlocks.

All three serialize duplicate processing of the same order, persist the result and stock change atomically, and use bounded backoff for known deadlock/lock timeout errors. A retry limit is an operational failure, not an out-of-stock decision.

## Decision

Keep the atomic conditional update as the provisional default for a single-SKU order. The SQL Server lab compared all three strategies: the atomic update gave the highest median reservation throughput under the tested workloads, all strategies preserved stock, and optimistic concurrency incurred more retries. The Azure SQL serverless run confirms the invariant, with atomic leading median throughput for last-item and hot-SKU workloads. Pessimistic led for distributed SKUs (23.48 versus 21.85 orders/s for atomic). Optimistic incurred 4,074 version-conflict retries; pessimistic incurred 65 lock-error retries; atomic incurred neither in the benchmark. These are three short repetitions per scenario, not production capacity evidence. Retain the simple invariant-preserving approach for the prototype, and revisit for multi-record invariants and the eventual deployment tier. More complex multi-line reservations are outside this experiment. Do not select a performance winner from SQLite measurements.

## Trade-offs

Optimistic concurrency can waste work at high conflict rates. Pessimistic concurrency can increase waiting and deadlock risk; keep transactions short and use a consistent lock order. The atomic approach is simpler for this particular invariant but does not automatically solve multi-record business rules.

## Validation

See [Week 4 lab](../week-4.md). The Azure SQL Database run on 23 December 2026 used General Purpose serverless (GP_S_Gen5_2), RCSI, 100 concurrent client threads and 27 batches; all 11 tests and all stock-integrity checks passed. Both raw datasets and the service/network limitations are linked in the report. Longer sustained-load tests and application integration remain open.
