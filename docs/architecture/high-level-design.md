# High-Level Design

## 1. Overview

The project is an event-driven retail inventory and order processing prototype running on Azure.

The architecture focuses on inventory consistency, concurrent order processing, infrastructure automation, security and workload scaling.

Status: Proposed

Version: 0.1

## 2. Design Inputs

- [Business Requirements](../requirements/business-requirements.md)
- [Functional Requirements](../requirements/functional-requirements.md)
- [Non-functional Requirements](../requirements/non-functional-requirements.md)
- [Constraints and Assumptions](../requirements/constraints-and-assumptions.md)
- [Cloud Adoption Framework](cloud-adoption-framework.md)
- [Well-Architected Framework](well-architected-framework.md)
- [Architecture diagram](diagrams/azure-architecture.svg) ([editable Draw.io source](diagrams/azure-architecture.drawio))
- [ADR 0001 — Network access](../adr/0001-paas-network-access.md)
- [ADR 0002 — Stock reservation and order retries](../adr/0002-stock-reservation.md)
- [ADR 0003 — Order status](../adr/0003-order-status.md)
- [ADR 0004 — Worker failure handling](../adr/0004-handle-order-processing-failures.md)

## 3. Architecture Components

| Component | Responsibility |
|---|---|
| FastAPI | Order submission, inventory queries and order status |
| Outbox Publisher | Send saved order events to Event Hubs and retry failed publishes |
| Python Event Worker | Event processing, stock reservation and failure handling |
| Azure Kubernetes Service | Container orchestration and workload scaling |
| Azure Container Registry | Container image storage |
| Azure Event Hubs | Inventory and order event streaming |
| Azure SQL Database | Inventory, orders, reservations, processing records and the order event outbox |
| Azure Blob Storage | Event Hubs checkpoints and partition ownership |
| Azure Key Vault | Secret and certificate management where required |
| Microsoft Entra ID | Identity and authentication |
| Azure Virtual Network | Network connectivity and segmentation |
| KEDA and HPA | Event-driven worker scaling and CPU-based API scaling |
| Azure Monitor | Application and infrastructure monitoring |
| Managed Prometheus and Grafana | Metrics collection and visualisation |
| Terraform | Azure infrastructure provisioning |
| GitHub Actions | CI/CD automation |
| Helm | Kubernetes application deployment |

## 4. Application Architecture

The API and worker run as separate Kubernetes deployments. The outbox publisher is a separate application role. Its deployment model remains open.

### API Service

- Accept inventory updates and validate incoming requests.
- Save each accepted order as `Pending` and write its event to the SQL outbox in the same transaction.
- Return `202 Accepted` with the order ID after that transaction commits.
- Provide inventory queries and expose order status through `GET /orders/{orderId}`.

### Outbox Publisher

- Read unpublished order events from the SQL outbox and send them to Event Hubs.
- Mark events as published after a successful send. Leave failed publishes available for retry.

### Event Worker

- Consume and validate inventory and order events.
- Use the order ID to detect repeat deliveries and reuse the saved outcome.
- Reserve stock when available and save the order result.
- Retry temporary failures and save invalid events for review before advancing the checkpoint.

## 5. Order Processing Flow

1. A client submits an order containing a product ID and quantity.
2. The API validates the request and assigns an order ID.
3. The API saves the `Pending` order and its outbox event in one Azure SQL transaction.
4. After the transaction commits, the API returns `202 Accepted` with the order ID.
5. The outbox publisher sends the saved event to Event Hubs.
6. The worker consumes the event. If the order already has a saved result, the worker skips the stock update.
7. For a new result, the worker checks and reduces available stock in a single conditional SQL update. It saves the result under the unique order ID in the same transaction. The result is `Reserved` when stock is reserved or `OutOfStock` when an existing product has insufficient stock.
8. The worker saves the checkpoint after the SQL transaction commits.

Clients can call `GET /orders/{orderId}` after acceptance. The order stays `Pending` until the worker records a result.

## 6. Data Architecture

Azure SQL Database is the system of record for inventory and orders.

The initial logical data model includes:

- Products
- Inventory
- Orders
- Reservations
- Processed events
- Order event outbox
- Processing exceptions

The order and its outbox event share one SQL transaction. Stock updates and order results share a separate transaction in the worker. A unique order ID ties each result to one order. The conditional stock update prevents two orders from reserving the same last item.

Event Hubs provides event retention and replay. It is not the authoritative inventory database.

Azure Blob Storage will be used for consumer checkpoints and partition ownership.

## 7. Event Processing and Reliability

Delivery can repeat if the publisher sends an event before recording the successful publish, or if the worker commits before saving its checkpoint. On repeat delivery, the worker reuses the saved order outcome and leaves stock unchanged.

For temporary errors, the worker retries the same event with increasing delays. If retries run out, it pauses the affected partition, raises an alert and keeps the previous checkpoint so processing can resume from that point after recovery.

For invalid events, the worker saves the event and the reason it failed. It advances the checkpoint only after that record is saved. The checkpoint covers only events handled in order within the partition.

## 8. Network Architecture

Development will use a single Azure region, a dedicated virtual network and an AKS subnet. Kubernetes Network Policies will control traffic between workloads.

Azure SQL, Event Hubs, Blob Storage and Key Vault will use restricted public endpoints in development. Each service allows the AKS subnet or its fixed outbound IP, depending on the network rules the service supports. The Azure SQL option **Allow Azure services and resources to access this server** stays off.

Review Private Link before using real customer data, if private connectivity becomes required, or if a service cannot enforce the intended restrictions. The final CIDR ranges, AKS networking model and service-specific network rules will be defined before provisioning.

## 9. Identity and Security

Application workloads will use Microsoft Entra Workload Identity where supported. The API needs SQL access to create orders and outbox records and to read inventory and order status. The outbox publisher needs SQL access to read and update outbox records and Event Hubs permission to send events. The worker needs Event Hubs receive permissions, SQL permissions to reserve stock and record results, and Blob Storage permissions for checkpoints. Grant Key Vault secret access only to workloads that need it.

GitHub Actions will authenticate to Azure through OIDC federation.

Azure RBAC, Kubernetes RBAC and database permissions will follow least-privilege principles.

Container image access will use the appropriate AKS identity and ACR permissions.

Secrets must not be stored in source control.

Data will be protected in transit and at rest.

## 10. Scaling and Observability

The API HPA will use CPU metrics. KEDA will use Event Hubs consumer lag to scale the worker through its HPA.

The initial scaling target is one to three worker replicas.

Scaling behaviour will be evaluated against Event Hubs partition capacity, database contention and available AKS node resources.

Monitoring will include:

- API latency and request failures.
- Event processing latency and throughput.
- Consumer lag.
- Worker errors, retries and alerts when partition processing pauses.
- Unpublished outbox events and publishing failures.
- CPU and memory utilisation.
- Database performance.
- Infrastructure costs.

## 11. Infrastructure and Deployment

Terraform will manage Azure infrastructure.

Infrastructure changes will be reviewed through pull requests and Terraform plans before apply.

Application images will be built through GitHub Actions and stored in ACR.

Helm will manage Kubernetes application deployments.

Infrastructure and application deployment workflows will be separated where practical.

## 12. AI-assisted Exception Analysis

AI-assisted analysis will be limited to reviewing synthetic inventory exceptions.

The analysis component will have read-only access to the required information and will not modify inventory, order or reservation records.

The model, hosting approach and access mechanism will be evaluated later.

## 13. Open Decisions

- Final Azure region and project budget.
- AKS node size, networking model and node count.
- Event Hubs tier, partition count and event partitioning strategy.
- Azure SQL service tier and database schema.
- Service-specific network rules for restricted public access.
- Outbox publisher deployment and polling interval.
- Invalid event storage location and recovery procedure.
- API access and authentication model.
- Monitoring retention and resource capacity.
- AI-assisted analysis implementation.

Architecture decisions will be documented separately in the ADR directory.

## 14. Limitations

This is a proposed architecture for a temporary portfolio prototype.

Production availability, multi-region disaster recovery and integration with existing retail systems are outside the current scope.

The design has not yet been deployed or validated. Implementation findings may require changes to the architecture.
