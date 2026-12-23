# Week 4 — Database concurrency

Week 3 uses SQLite with a conditional atomic update. This week compares the same reservation invariant with SQL Server/Azure SQL-compatible T-SQL.

## What is compared?

| Strategy | Stock access | Conflict handling |
|---|---|---|
| Atomic | UPDATE WHERE stock >= quantity | Database evaluates predicate atomically |
| Optimistic | SELECT stock, rowversion; conditional UPDATE | Stale version rolls back and retries |
| Pessimistic | SELECT WITH (UPDLOCK, ROWLOCK); then update | Contending writers wait; deadlock/timeout retries |

All strategies lock the order record to avoid duplicate stock deductions, and commit stock and final order status together. A failed transaction leaves the order pending. OutOfStock is a terminal result based on the stock observed at processing time; a new order is required after restocking. There are no restock operations in the benchmark.

## Test design

- 100 distinct orders, 100 concurrent client threads, quantity 1.
- Last item: one starting unit. Expected one Reserved, 99 OutOfStock, zero remaining.
- Hot SKU: 40 starting units. Expected 40 Reserved, 60 OutOfStock, zero remaining.
- Distributed: ten SKUs with sufficient stock. Expected 100 Reserved.
- Three repeats of each strategy/scenario; rotate order of strategy execution.
- Validate persisted outcomes and stock conservation per product.
- Separately test duplicate replay, rollback, forced stale version and the two-order last-item case.

The benchmark emits JSON lines with engine version, isolation configuration, counts, retries, conflicts, lock errors, P50/P95/P99 latency and throughput. Latency includes each worker's connection acquisition and transaction retries; throughput includes the whole batch. No API, Event Hubs or production traffic is included.

## Execution

See [lab instructions](../week4/README.md). The engine tests need a database named week4_lab. The temporary GitHub Actions SQL Server 2022 container enables read committed snapshot isolation for the test database. It cannot represent the performance of Azure SQL Database or a specific service tier.

## Evidence

Local Python syntax and three pure helper tests passed. The six existing Week 3 loopback HTTP/SQLite tests also passed in a separate copy (Python 3.12.16; locally installed FastAPI/Pydantic/Uvicorn versions differ from the repository pins). Four engine-backed tests were skipped locally because no SQL engine was configured. The first SQL Server run passed replay, last-item and rollback tests; the stale-version barrier timed out. The revised test uses a second connection to force an intervening write deterministically. Parameter casts and targeted index seeks avoid an implicit Unicode conversion and broad lock scans on the order lookup. The next run will verify the changes; no performance winner is claimed.

The separate lab uses synthetic rows and does not change the Week 3 API, SQLite database or outbox. Azure SQL integration, deployment configuration and real cloud measurements remain open. No Azure resource has been created for this experiment.

## References

- [SQL Server transaction locking and row versioning](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide)
- [rowversion](https://learn.microsoft.com/en-us/sql/t-sql/data-types/rowversion-transact-sql)
- [Table hints](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-table)
- [SQL Server Docker quickstart](https://learn.microsoft.com/en-us/sql/linux/install-upgrade/quickstart-install-docker)
