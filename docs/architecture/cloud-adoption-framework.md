# Cloud Adoption Framework

## Approach

This project uses the Microsoft Cloud Adoption Framework (CAF) as a guide for planning, deploying and operating the Azure environment.

Since this is an individual portfolio project, the approach is intentionally smaller than an enterprise cloud adoption programme.

## Strategy

The main goals are to improve inventory consistency, prevent overselling and demonstrate reliable event-driven order processing.

The project also provides practical experience with Azure architecture, Kubernetes, infrastructure automation and cloud operations.

Business objectives are documented in [Business Requirements](../requirements/business-requirements.md).

## Plan

The project follows an eight-week roadmap covering application development, concurrency control, infrastructure, security, scaling and testing.

Planning documents:

- [Functional Requirements](../requirements/functional-requirements.md)
- [Non-functional Requirements](../requirements/non-functional-requirements.md)
- [Constraints and Assumptions](../requirements/constraints-and-assumptions.md)

The budget, infrastructure capacity and final Azure region will be confirmed before deployment.

## Ready

The project will use a simplified Azure foundation rather than a full enterprise landing zone.

The initial plan includes:

- An existing Azure subscription.
- A dedicated project resource group, with additional service-managed resource groups where required.
- A virtual network and appropriate network segmentation.
- Resource naming and tagging conventions.
- Identity-based access and role assignments.
- Terraform-based infrastructure provisioning.
- Remote Terraform state with restricted access.
- Budget alerts and cost monitoring.

Sweden Central is the initial region candidate. Service availability, quotas and pricing must be checked before deployment.

## Adopt

This is a greenfield, cloud-native project. There is no existing application or on-premises infrastructure to migrate.

Application components will be developed locally, packaged into container images and deployed to Azure Kubernetes Service.

Azure Event Hubs and Azure SQL Database will support event processing and inventory consistency.

Infrastructure and application deployments will be version-controlled and automated where practical.

## Govern

The following governance controls are planned:

- Consistent resource naming and tagging.
- Budget alerts and regular cost reviews.
- Least-privilege resource access.
- Pull requests for infrastructure changes.
- Terraform plan review before deployment.
- Removal of unused resources.
- Evaluation of relevant Azure Policy controls.

Budget alerts will not be treated as a hard spending limit.

## Secure

The security approach includes:

- Microsoft Entra ID for identity management.
- Workload Identity for application access to supported Azure services.
- GitHub Actions authentication through OIDC.
- Azure Key Vault for secrets where required.
- Azure and Kubernetes RBAC.
- Network access restrictions and Kubernetes Network Policies.
- Encryption in transit and at rest.

AI-assisted inventory analysis will remain read-only.

## Manage

The operational approach will include:

- Application and infrastructure monitoring.
- Metrics, logs and alerts.
- Workload autoscaling.
- Failure simulations and recovery testing.
- Basic operational runbooks.
- Cost and resource utilisation reviews.

Operational findings will be documented during the implementation and final review stages.

## Scope and Limitations

This project does not implement a full enterprise Azure landing zone, management group hierarchy, shared platform services or multi-region disaster recovery.

CAF is used to guide architecture and operational decisions within the project budget and time constraints.

The controls described in this document are planned unless implementation evidence is available.

## Reference

- [Microsoft Cloud Adoption Framework for Azure](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/overview)