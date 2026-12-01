# ADR 0004 — Handle order processing failures

**Status:** Accepted

## Context

The worker may fail to process an order because Azure SQL is temporarily unavailable or because the event is invalid.

## Decision

For a temporary error, retry the same event with increasing delays. If the retries fail, pause processing for that partition and raise an alert. Keep the checkpoint at the last successfully handled event so the worker can retry after recovery.

For an invalid event, save it with the reason it failed so we can review it later. Continue processing and advance the checkpoint only after that record has been saved.

## How we will test it

- Make SQL temporarily unavailable. Check that the worker retries and does not skip the order.
- Send an invalid event followed by a valid one. Check that the invalid event is saved for review and the valid one is processed.