# Azure AKS Inventory & Order Processing Challenge

An eight-week solo engineering project to design and build an Azure prototype for inventory updates and order processing in a fictional retail scenario.

**This is a working prototype, not a production-ready system.** All project data will be synthetic. This is a solo portfolio project with AI assistance for parts of the implementation, testing and documentation; external references are credited in this repository.

## Week 3 demo

[Try the live demo](https://2by-cloud.github.io/azure-aks-inventory-order-processing/) · [Download the demo video (MP4)](https://github.com/2by-cloud/azure-aks-inventory-order-processing/releases/download/week-3-demo/week-3-demo.mp4) · [Test results](docs/week-3.md)

Select **Run last-item test** to queue two orders for one remaining unit. The worker processes them in sequence. One order is reserved and the other is marked out of stock. Try adding stock and replaying the same delivery to see how duplicate events are handled.

The demo runs Python and SQLite in your browser. Refresh the page to reset the data.

[![Two orders for one unit of P-001. One reserved, one out of stock, zero units left.](docs/week-3-reservations.png)](https://2by-cloud.github.io/azure-aks-inventory-order-processing/)

## The challenge

Stores, warehouses, and online shops send inventory updates that may arrive late or more than once. When several customers try to order the last available item at the same time, the system must prevent overselling and keep stock records accurate.

This project explores how to handle these challenges through architecture design, implementation, and failure testing on Azure.

## Project goals

- Design an event-processing flow that handles duplicate, delayed, and failed messages.
- Compare optimistic and pessimistic concurrency approaches for stock reservations in Azure SQL.
- Provision Azure infrastructure with Terraform.
- Scale event consumers based on backlog and application services based on resource usage.
- Monitor service health, processing delays, errors, and stock exceptions.
- Test how the prototype responds to failures and document recovery results.
- Document architecture decisions, test results, migration considerations, and estimated Azure costs.
- Explore an AI-assisted feature that summarizes stock exceptions and suggests investigation steps.

## Planned architecture

The prototype is planned to use:

- **Azure Kubernetes Service (AKS)** to run application services and event consumers.
- **Azure Event Hubs** to receive inventory and order events.
- **An application-managed quarantine flow** to store messages that repeatedly fail processing. Event Hubs does not provide a native dead-letter queue.
- **Azure SQL** to store inventory, orders, and reservation data.
- **Azure Container Registry (ACR)** to store container images.
- **KEDA** to scale event consumers based on the Event Hubs backlog.
- **HPA** to scale application services based on resource usage.
- **Azure Monitor, Managed Prometheus, and Grafana** for observability.
- **Key Vault, Workload Identity, OIDC, RBAC, and NetworkPolicy** for secrets management, identity, access control, and network traffic rules.

Microsoft’s Cloud Adoption Framework and Well-Architected Framework will inform the design. Architecture decisions will be documented as Architecture Decision Records (ADRs).

## Infrastructure and CI/CD

[Week 5](docs/week-5.md) defines the Azure network, AKS, and ACR in [Terraform](infrastructure/terraform/README.md), including two registry profiles and offline mock-plan checks. No new Azure infrastructure is deployed under the current zero-additional-spend constraint.

GitHub Actions runs credential-free Terraform validation on pull requests. Live Terraform plans and deployment automation are planned for a separately approved budget and secure state backend. Infrastructure changes will be applied only after approval. Helm will be used to package and deploy the application to AKS.

## Failure testing and AI-assisted review

The prototype will simulate delayed and duplicate events, repeated message failures, and service interruptions. Results and recovery behavior will be documented.

An AI-assisted feature will summarize stock exceptions, highlight patterns, and suggest possible causes or investigation steps. I will review its output; it will not make operational decisions or take automated actions.

## Eight-week plan

The plan may change as the project progresses.

1. Define requirements, architecture, and initial ADRs.
2. Create the application and event-processing prototype.
3. Implement inventory updates and order reservations.
4. Compare concurrency approaches in Azure SQL.
5. Provision Azure infrastructure with Terraform.
6. Add CI checks, identity, access controls, and network policies.
7. Add scaling, monitoring, and failure simulations.
8. Review results, document costs, and publish findings.

## Repository contents

This repository will include source code, Terraform configuration, architecture diagrams, ADRs, test results, project notes, and references as they are created.

## Progress updates

I plan to share progress every Wednesday, covering completed work, challenges, decisions, and next steps.

## Data and security

All project data is synthetic. Do not commit passwords, access tokens, private keys, or other secrets to this repository.

## References

External documentation, tools, and other references used during the project will be listed here or linked from the relevant project documents.

## Status

**In progress.** Planned components and technologies may change as the project develops.

## Run the local prototype

[Watch the Week 2 demo](https://github.com/2by-cloud/azure-aks-inventory-order-processing/releases/tag/demo_video)

From a clean checkout, start the API:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app
```

In a second terminal, from the repository root, initialize the sample stock:

```sh
.venv/bin/python worker.py --seed-demo-stock
```

A fresh local database starts with one unit of product `P-001`. In the FastAPI
docs at `http://127.0.0.1:8000/docs`, submit `POST /orders` with
`{"product_id":"P-001","quantity":1}`. The API returns HTTP 202 and an order ID
with status `Pending`.

Process the order locally, replacing `ORDER_ID` with the returned ID:

```sh
.venv/bin/python worker.py --order-id ORDER_ID
```

Use `GET /orders/{order_id}` to verify `Reserved`. Submit and process a second
order for the same product to verify `OutOfStock`. Processing the first order
again returns its existing status without deducting stock a second time.

The worker processes SQLite outbox events by order ID. Run it manually for
each order. The seed command preserves any stock already in the local database.

## Week 3 — Inventory updates and reservations

See [Week 3 notes](docs/week-3.md) for request examples, design decisions and
local evidence. With the virtual environment above, run the integration tests
and isolated demo from the repository root:

```sh
.venv/bin/python -m unittest -v
.venv/bin/python test_week3.py
```

## Week 4 — SQL concurrency comparison

The isolated [SQL reservation lab](week4/README.md) compares atomic, optimistic and pessimistic reservations. See the [experiment design and evidence](docs/week-4.md) and [ADR 0005](docs/adr/0005-sql-concurrency.md). The Week 3 local demo remains unchanged. The lab was also validated on live Azure SQL Database (27 batches and 11 passing tests); application integration remains open.

## Week 5 — Terraform infrastructure foundation

See the [Week 5 report](docs/week-5.md), [target topology](docs/architecture/week-5-foundation.md), [ADR 0006](docs/adr/0006-terraform-foundation.md), and [Terraform module and runbook](infrastructure/terraform/README.md). This is an offline-validated infrastructure design, not a live AKS/ACR deployment.
