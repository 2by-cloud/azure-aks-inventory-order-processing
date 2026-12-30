# Week 5 — Azure infrastructure with Terraform

30 December 2026

## Goal

Turn the infrastructure design into a reproducible Terraform configuration for a small inventory prototype. The owner has requested zero additional spend. AKS Free only covers cluster management, so this week stops at credential-free validation rather than deploying chargeable AKS/ACR resources.

The existing Week 4 database and application remain untouched.

## Design

| Area | Terraform decision | Reason |
|---|---|---|
| Organization | Dedicated resource group and tags | Separate ownership and later cleanup; no existing SQL resources in state |
| Network | VNet with node and private-endpoint subnets | Segment platform and future data-plane connections |
| Kubernetes | Private API, Free management tier, two fixed D4s_v5 system nodes | Small non-production profile; no uptime SLA, VM charges would apply |
| Addressing | Azure CNI Overlay and Cilium | Lower VNet IP consumption, policy-capable data plane |
| Registry | Basic authenticated public ACR; alternate Premium private ACR | Explicit cost vs network isolation trade-off |
| Identity | Entra RBAC, separate managed cluster/kubelet identities, scoped AcrPull | No registry admin password or Kubernetes local credentials |
| Cost | Default-false plan/apply guard; no Azure login or apply in CI | Prevent accidental provisioning; not a hard budget |
| State | Local isolated state for offline tests; remote state is a future prerequisite | Avoid creating unnecessary storage or exposing state in Git |

The security group uses Azure's baseline default rules with no custom public inbound rule. Node public IPs and AKS public API access are disabled; the explicit Standard Load Balancer outbound path still reaches public services. Pod-level policy, controlled egress, workload identity federation, Event Hubs, SQL integration, Key Vault and monitoring require later work. No production networking or SLA claim is made.

- [Planned infrastructure diagram](architecture/week-5-foundation.md)
- [ADR 0006](adr/0006-terraform-foundation.md)
- [Terraform module and runbook](../infrastructure/terraform/README.md)

## Cost review

| Component | New cost this week | If actually deployed |
|---|---|---|
| AKS Free control plane | None created | Free management tier only |
| 2 x D4s_v5 nodes and OS disks | None created | VM and disk charges, including potential upgrade surge |
| Standard Load Balancer, public outbound IP and traffic | None created | Network costs based on configuration and use |
| ACR Basic or Premium | None created | Registry and possibly excess storage/transfer charges |
| AKS private DNS; optional ACR endpoint and DNS | None created | DNS, Private Link, and applicable data charges |
| Remote Terraform state | None created | Storage/operations/networking costs if a backend is added |
| CI | Standard public GitHub-hosted runner only | No larger runners or artifact/cache storage in this workflow |

The above is a component inventory, not a quote or final cost report. A deployment estimate must use current Sweden Central pricing, actual SKU availability, expected runtime hours and network/storage assumptions. Multiply the node hourly price by two and by running hours, add disks, registry, DNS, load-balancer, IP and expected egress; include upgrade capacity and optional Private Link. Do not deploy under a zero-spend constraint. Azure Budget alerts may warn about spending but are not a hard stop. No billing claims are made about the existing Week 4 environment.

## Validation

- Local formatting, static CIDR containment/non-overlap checks and provider initialization passed with Terraform 1.14.4 and AzureRM 5.14.0. The execution sandbox prevents the provider from opening its local IPC socket, so schema and mocked plan checks are delegated to the standard GitHub-hosted runner.
- The [initial CI run](https://github.com/2by-cloud/azure-aks-inventory-order-processing/actions/runs/52787172753) passed formatting and initialization but rejected the ACR role assignment mode argument in AzureRM 4.65.0. The provider was updated to 5.14.0 (signed Linux and Apple Silicon locks), which supports explicit registry RBAC mode, and AKS manual node provisioning was explicitly configured. See [PR 8 checks](https://github.com/2by-cloud/azure-aks-inventory-order-processing/pull/8/checks) for the corrected revision's results.
- Mocked test cases: reject the default billable plan, reject an invalid name, verify the Basic profile, and verify the Premium private profile. Tests use synthetic IDs and plan only. No Azure credentials are provided.
- Live Azure plan, apply, actual AKS cluster and image pull, DNS/network reachability, quota, RBAC propagation and runtime policy behavior are **not** validated.

## References

- [Microsoft AKS cost-management guidance](https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers)
- [AKS system pools](https://learn.microsoft.com/azure/aks/use-system-pools)
- [Azure CNI Overlay](https://learn.microsoft.com/azure/aks/concepts-network-azure-cni-overlay)
- [Private AKS clusters](https://learn.microsoft.com/azure/aks/private-clusters)
- [ACR SKU comparison](https://learn.microsoft.com/azure/container-registry/container-registry-skus)
- [AKS managed identities and ACR](https://learn.microsoft.com/azure/aks/cluster-container-registry-integration)
- [Terraform tests and provider mocking](https://developer.hashicorp.com/terraform/language/tests/mocking)
- [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/)
