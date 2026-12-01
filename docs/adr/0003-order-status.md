# ADR 0003 — Order status

**Status:** Accepted

## Context

The API accepts orders, and the worker reserves stock later. Customers need to know whether their order is still being processed or whether stock has been reserved.

## Decision

Save the new order as 'Pending' in Azure SQL. Save the event to be published in the same SQL transaction so it can be sent to Event Hubs even if the API stops after saving the order. Once the transaction commits, return '202 Accepted' with the 'orderId'.

Customers can check the result with 'GET /orders/{orderId}'. The worker sets the status to 'Reserved' if it reserves stock, or 'OutOfStock' if stock is insufficient.

## How we will test it

- Submit an order while the worker is stopped. Check that the API returns '202' and the status is 'Pending'.
- Start the worker and check that the order reaches 'Reserved' or 'OutOfStock', depending on available stock.
- Simulate a publish failure and check that the saved event can be sent later.