# ADR 0002 — Stock reservation and order retries

**Status:** Accepted

## Context

Two orders can try to reserve the last item at the same time. The worker can also receive the same order again if it stops after saving the stock change but before saving its checkpoint.

## Decision

Use one SQL 'UPDATE' to check and reduce stock. The update succeeds only if enough stock is available. If it updates zero rows for an existing product, record the order as out of stock.

Store a unique 'OrderId' and the order result in the same SQL transaction as the stock update. If the worker receives the same order again, it uses the saved result and skips the stock update. The worker saves its checkpoint after the SQL transaction commits.

## How we will test it

- Send two different orders for the last item. Check that only one reservation succeeds and stock ends at zero.
- Stop the worker after the SQL commit and before the checkpoint. Restart it and check that the same order does not reduce stock again.