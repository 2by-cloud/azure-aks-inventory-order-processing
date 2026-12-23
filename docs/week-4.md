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

Local Python syntax and three pure helper tests passed. The six existing Week 3 loopback HTTP/SQLite tests also passed in a separate copy (Python 3.12.16; locally installed FastAPI/Pydantic/Uvicorn versions differ from the repository pins). Four engine-backed tests were skipped locally because no SQL engine was configured. The first SQL Server run passed replay, last-item and rollback tests; the stale-version barrier timed out. The revised test uses a second connection to force an intervening write deterministically. Parameter casts and targeted index seeks avoid an implicit Unicode conversion and broad lock scans on the order lookup. The revised run succeeded: 7/7 tests passed (including all four SQL integration tests). The 27 benchmark batches completed with 2,700 order attempts and all integrity checks passed.

The separate lab uses synthetic rows and does not change the Week 3 API, SQLite database or outbox. The isolated lab was subsequently run on Azure SQL Database; the cloud measurements are reported separately below. Integration of the lab strategy into the application and its AKS deployment are outside Week 4.

## Observed SQL Server results — 23 December 2026

[GitHub Actions run 51395921628](https://github.com/2by-cloud/azure-aks-inventory-order-processing/actions/runs/51395921628) tested commit `e39c2a16d33436f97622e4a7349d1203657ddb22`. Environment: SQL Server 2022 Developer Edition 16.0.4335.5, Linux x64, Python 3.12.16, READ_COMMITTED_SNAPSHOT enabled, ODBC 18. Each strategy was run three times per scenario. The row data is preserved in [week-4-results.ndjson](week-4-results.ndjson).

| Scenario | Strategy | Median batch throughput (orders/s) | Median trial P95 (ms) | Conflicts across 3 trials | Lock errors across 3 trials |
|---|---|---:|---:|---:|---:|
| last_item | atomic | 999.20 | 98.13 | 0 | 0 |
| last_item | optimistic | 765.78 | 128.09 | 111 | 0 |
| last_item | pessimistic | 583.95 | 165.04 | 0 | 0 |
| hot_sku | atomic | 837.67 | 118.01 | 0 | 0 |
| hot_sku | optimistic | 196.38 | 443.41 | 1348 | 0 |
| hot_sku | pessimistic | 612.84 | 157.68 | 0 | 0 |
| distributed | atomic | 1003.84 | 90.87 | 0 | 0 |
| distributed | optimistic | 343.67 | 251.81 | 665 | 0 |
| distributed | pessimistic | 918.56 | 102.83 | 0 | 0 |

All 27 trials satisfied the stock conservation invariant. Each last-item batch persisted 1 Reserved and 99 OutOfStock; each hot-SKU batch persisted 40 Reserved and 60 OutOfStock; distributed batches persisted 100 Reserved. No lock timeout/deadlock retry was observed in the benchmark. Optimistic retries totaled 2,124 across the nine optimistic batches.

The atomic update gave the highest median throughput in all three scenarios in this run. The optimistic method produced more retries when many orders competed for the same SKU. The pessimistic method traded potential waiting for fewer application-level conflicts. This supports retaining the conditional UPDATE as a provisional default for a single-item reservation, not as a universal choice.

The measured P95 is the median of three separately calculated trial P95 values, not the combined percentile over all requests. These short batches on one ephemeral host measure reservation-only work (including connection acquisition), not Azure SQL, full API latency, or sustained production throughput. The Azure SQL repeat below records a service tier, isolation settings and network path. Longer sustained-load runs remain necessary.

The first run's [failed synchronization test](https://github.com/2by-cloud/azure-aks-inventory-order-processing/actions/runs/51395475807) was retained in history; the second run validated the revised deterministic version-conflict test.

## Azure SQL Database results — 23 December 2026

The same lab was executed on a dedicated Azure SQL Database in Sweden Central using source commit `429b62662c1eed54ae117671ea81eb8968e94917`. The client was an ephemeral Azure Cloud Shell session (portal session region UK West), using Python 3.12.16 and ODBC Driver 18 over the public TLS endpoint. Authentication used the signed-in Microsoft Entra identity and Azure CLI token, with no SQL password. The only permitted client IP was temporarily allowlisted, then removed.

- Engine: SQL Azure 12.0.2000.8, EngineEdition 5.
- Service objective: General Purpose serverless Gen5, `GP_S_Gen5_2` (maximum 2 vCores), 32 GB maximum data size; READ_COMMITTED_SNAPSHOT enabled.
- All 11 tests passed without skips in 11.109 s, including four engine integration tests and four mocked authentication tests.
- 100 orders, 100 concurrent client threads, three repeats per strategy/scenario — 27 batches and 2,700 order attempts. All 27 passed integrity checks.
- Raw measurements: [week-4-azure-results.ndjson](week-4-azure-results.ndjson). SHA-256: `452026c7c64669a8f72e9a366fe0924d77d92c469d5a1644c3a1f6a354db78af`.

| Scenario | Strategy | Median batch throughput (orders/s) | Median trial P95 (ms) | Conflicts across 3 trials | Lock errors across 3 trials |
|---|---|---:|---:|---:|---:|
| last_item | atomic | 26.84 | 3705.61 | 0 | 0 |
| last_item | optimistic | 26.29 | 3773.03 | 0 | 0 |
| last_item | pessimistic | 10.88 | 8899.99 | 0 | 2 |
| hot_sku | atomic | 18.05 | 5537.69 | 0 | 0 |
| hot_sku | optimistic | 14.56 | 6826.21 | 3414 | 0 |
| hot_sku | pessimistic | 10.27 | 9444.42 | 0 | 63 |
| distributed | atomic | 21.85 | 4454.56 | 0 | 0 |
| distributed | optimistic | 19.76 | 4683.37 | 660 | 0 |
| distributed | pessimistic | 23.48 | 4168.11 | 0 | 0 |

All last-item batches reserved exactly one unit; all hot-SKU batches reserved 40; all distributed batches reserved 100 and left 900 units. There was no overselling or duplicate deduction in the tested scenarios. The optimistic method retried 4,074 version conflicts across its nine batches. The pessimistic method retried 65 lock errors. No benchmark batch failed.

The atomic update had the highest median throughput for last_item and hot_sku. On hot_sku it handled about 24% more orders/s than optimistic and 76% more than pessimistic. Pessimistic had the highest distributed-workload median throughput (23.48 versus 21.85 orders/s for atomic), so atomic was not the fastest in every Azure scenario. The atomic approach remains a reasonable provisional default for the single-SKU invariant; the three strategies have different trade-offs as contention changes.

These measurements include connection acquisition and retries, not end-to-end API latency. The cloud and CI runs use different machines, service capacities and network paths, so the absolute throughput gap cannot be attributed to concurrency control or Azure alone. Three short repetitions at one service objective do not establish production capacity or statistical significance.

### Cost and access

The dedicated serverless database was created using the Azure SQL free offer. Post-run management query confirmed `useFreeLimit=true`, `freeLimitExhaustionBehavior=AutoPause`, and `autoPauseDelay=60` (minutes). The free allowance is not unlimited; paid overage was not selected. No additional paid resources were provisioned for this run. Cloud Shell was ephemeral with no dedicated storage account. Post-run firewall rule count was zero; the broad Azure-services rule was removed during setup and the temporary single-IP rule was removed after testing. Final invoice reporting can lag; this is a record of the verified configuration, not a final billing statement. The database is retained for follow-up and configured to auto-pause.

See the [Azure SQL validation runbook](../week4/azure-sql-runbook.md) for reproduction. Major open items: integrate the reservation approach into the application later, test multi-item orders, and repeat longer workloads on the intended deployment tier.

## References

- [SQL Server transaction locking and row versioning](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide)
- [rowversion](https://learn.microsoft.com/en-us/sql/t-sql/data-types/rowversion-transact-sql)
- [Table hints](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-table)
- [Azure SQL Database free tier](https://learn.microsoft.com/azure/azure-sql/database/free-tier)
- [SQL Server Docker quickstart](https://learn.microsoft.com/en-us/sql/linux/install-upgrade/quickstart-install-docker)
