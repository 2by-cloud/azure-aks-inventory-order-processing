# ADR 0006 — Terraform foundation and cost boundary

**Status:** Proposed; offline validation only. Live deployment is not approved.

## Context

The Week 4 SQL tests preserved stock consistency. The next step is a repeatable platform for containerized API and event consumers. The project still has a zero-additional-spend constraint and must not accidentally create paid infrastructure. The earlier Azure SQL test environment has separate ownership and state.

## Options

1. Deploy AKS and ACR immediately. The AKS Free management tier would not eliminate node, disk, network or registry charges.
2. Use Terraform with an authenticated plan and approved apply. This can reveal region/quotas and deployment differences but requires subscription access, a secure state and a spending decision.
3. Build the actual Terraform configuration and validate it with a locked provider schema and mocked plans, without an Azure login or apply. This is safe within the current constraint but cannot prove Azure accepts or runs the deployment.

## Decision

Use option 3 now. Keep the Terraform module ready for review, with a default-false cost approval guard and no deployment workflow. Use Sweden Central as the candidate region, a private AKS API, Entra RBAC, pre-created cluster and kubelet identities, Azure CNI Overlay with Cilium, and one small fixed two-node system pool.

Keep two registry profiles: Basic with authenticated public access for the cost-conscious lab, and an explicitly selected Premium profile with public access disabled, Private Link and private DNS for network-restricted deployments. Basic is not a private-network registry. Both have a cost; neither will be deployed without approval. Use the registry RBAC permission mode and scope AcrPull to the kubelet identity.

Use isolated local validation state for now. Secure remote state, a private management/CI path and workload security are prerequisites for any later apply.

## Trade-offs

- AKS Free tier has no financially backed control-plane uptime SLA; node resources are still billed. Two nodes share system and workload pods in the lab; production workloads should use separately sized, redundant user pools.
- Private AKS improves control-plane exposure but requires a reachable private management network. Run Command is disabled rather than a bypass. No VPN/Bastion/runner is created.
- Azure CNI Overlay reduces VNet address consumption, while Cilium supports declarative network policy. Enforcement requires actual manifests and runtime validation.
- Premium ACR and Private Link provide network isolation at a higher recurring cost. Basic does not permit the same private connectivity. Image pulling uses managed identity, but authentication is not equivalent to network isolation.
- Mock tests exercise Terraform schema and intended configuration relationships, not Azure service availability, IP assignment, RBAC propagation, policy enforcement or real cost.

## Validation

See [Week 5](../week-5.md), [topology](../architecture/week-5-foundation.md) and [Terraform runbook](../../infrastructure/terraform/README.md). Live deployment is blocked pending budget approval, version and quota checks, private access, and secure remote state.
