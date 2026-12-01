# Well-Architected Framework

## Approach

The Azure Well-Architected Framework is used to evaluate the architecture against its five pillars.

The focus is on practical design decisions and trade-offs that fit the scope of an eight-week portfolio project.

The initial quality targets are defined in [Non-functional Requirements](../requirements/non-functional-requirements.md).

## 1. Reliability

Inventory consistency is the main reliability concern. Concurrent orders, duplicate events and worker failures must not corrupt inventory records.

Planned approach:

- Database transactions for consistent inventory updates.
- Optimistic and pessimistic concurrency control.
- Idempotent event processing.
- Bounded retries for temporary failures.
- Event checkpointing and recovery.
- Application-managed quarantine for unprocessable events.
- Kubernetes health probes.

Trade-off: Reliable event processing requires additional application logic and testing. Multi-region disaster recovery is outside the project scope.

Validation: Concurrent order tests, duplicate event replay and worker failure simulations.

Related requirements: NFR-001, NFR-002, NFR-006, NFR-007.

## 2. Security

The project will use identity-based access wherever supported.

Planned approach:

- Microsoft Entra Workload Identity for application access.
- GitHub Actions authentication through OIDC.
- Least-privilege Azure and Kubernetes RBAC.
- Azure Key Vault for secrets where required.
- Network access restrictions and Kubernetes Network Policies.
- Encryption in transit and at rest.
- Read-only access for AI-assisted inventory analysis.

Trade-off: Identity and network controls increase configuration complexity but reduce unnecessary access and reliance on stored credentials.

Validation: Authentication tests, permission checks, network access tests and secret scanning.

Related requirement: NFR-008.

## 3. Cost Optimization

Infrastructure costs must remain appropriate for a small, temporary prototype.

Planned approach:

- Select resource sizes based on the expected workload.
- Use a single Azure region.
- Configure budget alerts and resource tags.
- Monitor compute, database and observability costs.
- Review log volume and retention.
- Remove resources when they are no longer needed.

Trade-off: Smaller resource sizes reduce costs but may limit throughput, scaling and availability.

AKS is included partly to support Kubernetes and platform engineering learning objectives. Simpler hosting alternatives will be considered in the architecture decision records.

Validation: Estimated versus actual infrastructure costs and resource utilisation.

Related requirement: NFR-010.

## 4. Operational Excellence

Infrastructure and application changes should be reproducible and easy to review.

Planned approach:

- Terraform for infrastructure provisioning.
- GitHub pull requests and automated CI checks.
- Terraform plan review before apply.
- Helm for Kubernetes deployments.
- Azure Monitor, Prometheus and Grafana for observability.
- Basic operational runbooks.
- Architecture decision records and weekly progress reviews.

Trade-off: Automation and monitoring require initial setup time but improve consistency and troubleshooting.

Validation: Infrastructure provisioning tests, CI checks, deployment validation and monitoring tests.

Related requirements: NFR-009, NFR-011.

## 5. Performance Efficiency

The system should handle concurrent orders and changing event volumes without compromising inventory integrity.

Planned approach:

- Asynchronous event processing with Azure Event Hubs.
- Horizontal worker scaling using KEDA and HPA.
- Appropriate CPU and memory requests and limits.
- Database connection and transaction management.
- Evaluation of Event Hubs partition capacity.
- Measurement of API latency, event processing latency and throughput.

Trade-off: Increasing worker replicas may increase database contention. Scaling decisions must consider the capacity of downstream services.

Validation: Baseline load tests, scaling tests and comparison of concurrency control methods.

Related requirements: NFR-003, NFR-004, NFR-005, NFR-012.

## Open Decisions

- AKS node capacity and scaling limits.
- Event Hubs tier and partition count.
- Azure SQL service tier.
- Network access model.
- Monitoring configuration and retention.
- Final project budget.

## Review

This document represents the initial architecture assessment. The proposed controls and performance targets have not yet been validated.

The assessment will be updated based on implementation results, failure simulations, load tests and actual infrastructure costs.

## Reference

- [Azure Well-Architected Framework](https://learn.microsoft.com/en-us/azure/well-architected/)