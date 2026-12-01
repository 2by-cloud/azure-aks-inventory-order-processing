# Constraints and Assumptions

## 1. Project Constraints

| ID | Constraint | Description |
|---|---|---|
| CON-001 | Time | The project is limited to eight weeks. |
| CON-002 | Budget | Azure spending must remain within a defined personal project budget. |
| CON-003 | Team Size | The project is designed, developed and operated by one person. |
| CON-004 | Local Environment | Development takes place on an Apple Silicon Mac with 16 GB RAM. |
| CON-005 | Data | Only synthetic inventory and order data will be used. |
| CON-006 | Deployment Scope | The initial deployment will use a single Azure region. |
| CON-007 | Availability | Production SLAs and multi-region disaster recovery are outside the project scope. |

## 2. Assumptions

- The Azure subscription remains active throughout the project.
- Required Azure services and VM capacity are available in the selected region.
- The synthetic workload is sufficient to demonstrate concurrency, event processing and scaling behaviour.
- Application components can be packaged into container images compatible with the target AKS nodes.
- Infrastructure can be provisioned and removed using Terraform.
- Performance targets may be adjusted after baseline testing.

These assumptions will be reviewed during implementation.

## 3. Azure Region

Sweden Central is the initial candidate region. West Europe and North Europe will be considered as alternatives.

The final selection will depend on:

- Service and SKU availability.
- Resource quotas.
- Infrastructure pricing.
- Network latency.
- Availability zone support.

## 4. Dependencies

- An active Azure subscription with the required permissions.
- Azure service availability and sufficient resource quotas.
- GitHub and GitHub Actions.
- Terraform and Azure provider compatibility.
- Container image and database driver compatibility.
- Network connectivity to Azure services.

## 5. Risk Register

| ID | Risk | Mitigation |
|---|---|---|
| R-001 | Unexpected Azure costs | Configure budget alerts, monitor spending and remove unused resources. |
| R-002 | ARM64 compatibility issues | Validate container images against the target deployment platform. |
| R-003 | Insufficient Azure quotas | Check service quotas before provisioning. |
| R-004 | Database contention | Compare concurrency control methods and run load tests. |
| R-005 | Duplicate event processing | Implement and test idempotent operations. |
| R-006 | Credential exposure | Use identity-based authentication and keep secrets out of source control. |
| R-007 | Project delays | Review progress weekly and control project scope. |
| R-008 | High monitoring costs | Control log volume, retention and monitoring resource usage. |

## 6. Cost and Resource Management

The project budget will be defined before Azure infrastructure is deployed.

Resources will be provisioned when needed for implementation and testing. Unused resources will be removed where practical.

Azure budget alerts will be used to monitor spending. They are not a hard spending limit.

## 7. Open Decisions

- Final Azure region.
- Total project budget.
- AKS node size and initial node count.
- Azure SQL service tier.
- Event Hubs capacity and partition count.
- Monitoring configuration and retention period.

These decisions will be documented during architecture design and cost estimation.