# Week 5 — Terraform foundation

This root module defines a dedicated **non-production** Azure landing area for the retail inventory prototype. It is not deployed. The Week 4 SQL laboratory and its resource group are not referenced, imported or modified here.

## Safe validation (no Azure account needed)

Terraform 1.14.4 and AzureRM 5.14.0 are used for repeatable tests. The provider lock file pins the selected provider and package checksums. On the Mac or a CI runner, from the repository root:

```bash
cd infrastructure/terraform
terraform version
terraform fmt -check -recursive
terraform init -backend=false -input=false -lockfile=readonly
terraform validate
terraform test
```

The test files use a mocked AzureRM provider with fictitious identifiers and only plan operations. A real provider binary/schema is downloaded but Azure is not contacted for deployment. No credentials, real subscription, remote state storage, or cloud resources are required. The cost approval check is exercised in a test that is expected to fail planning when approval is false.

## Planned topology

- Region: Sweden Central, subject to quota and availability.
- Separate project resource group, AKS-managed node resource group, and VNet. One node subnet and one reserved private-endpoint subnet.
- Private AKS API with no public FQDN, no local Kubernetes accounts, no Run Command and no node public IPs. Entra RBAC, OIDC issuer and Workload Identity prerequisites are enabled.
- Azure CNI Overlay with Cilium network policy enforcement. Workload NetworkPolicy manifests come in Week 6; the data plane alone does not isolate workloads.
- AKS Free management tier, manual node provisioning with a fixed two-node Ubuntu system pool (Standard_D4s_v5, 64 GiB managed OS disk per node). No separate workload pool yet; this is a lab trade-off, not the production recommendation.
- Basic ACR by default: public authenticated endpoint, admin disabled. Optional Premium ACR profile disables public access and creates a private endpoint, private DNS zone and link. Neither registry tier is free.
- User-assigned identities: one for AKS control plane, one for kubelet. ACR pull is scoped to the registry and assigned to kubelet, not the application service account.

See the [Week 5 report](../../docs/week-5.md) and [ADR 0006](../../docs/adr/0006-terraform-foundation.md).

## Cost boundary — do not apply

The owner constraint is zero additional spend. **Do not run a real apply under that constraint.** Free AKS cluster management does not cover VM nodes, disks, load balancer, public egress IP, registry, private endpoint or DNS. No resources are provisioned by this module by default. A Terraform precondition blocks a normal plan/apply unless the explicit cost approval variable is true; this is a review guard, not an Azure spending limit. Never change it merely to make a plan pass. No authenticated plan/apply runs in GitHub Actions.

The repository uses a local backend for safe lab validation. Before an approved deployment, plan the remote state separately: use an existing/specially approved storage account, Microsoft Entra authentication (no shared access keys), least-privilege Blob permissions, locking, encryption, restricted network access and state backup/versioning. Creating backend storage also has a cost. Never commit state, real tfvars or a binary saved plan. A saved plan can contain sensitive data.

## Prerequisites for a future, explicitly approved Azure deployment

Do not perform these activities while the zero-budget constraint is active. Review and price both profiles using the Azure Pricing Calculator. Verify subscription, region, resource provider registrations (no automatic registration), AKS version, D-series quota for two nodes plus surge, ACR name uniqueness, existing Entra security group, role-assignment permissions, and a private management path. Verify addresses do not overlap with any network that will be peered or connected. Choose a real, unique suffix; never publish actual IDs or secrets. Use the example file only as a template.

Read-only checks after signing in on the intended account:

```bash
az account show --query '{name:name,state:state}' -o table
az aks get-versions --location swedencentral -o table
az vm list-skus --location swedencentral --size Standard_D4s_v5 -o table
az vm list-usage --location swedencentral -o table
```

After a separate cost approval, use a private state backend and a least-privilege deployment identity able to create the specified resources and narrowly scoped role assignments. The Azure Resource Manager provider has automatic provider registration disabled. Verify the needed providers first; registration itself is a subscription change. Copy the example to ignored `terraform.tfvars` and supply the actual values securely. Set the cost guard only with explicit approval. Review a live `terraform plan` (it reads real Azure state and can reveal identifiers; don't publish it). Require owner approval of that exact plan before an apply. There is deliberately no apply workflow.

Managed identity authorization may take time to propagate. Terraform dependencies establish assignment order but do not guarantee immediate role propagation. Confirm access in Azure before deploying workloads. Do not broaden grants or expose the private API as a shortcut.

The private cluster requires a client with VNet/private DNS reachability, e.g. an approved existing private path. Standard public GitHub runners cannot reach the API directly; the later deploy workflow needs a separate private execution design. No jump host, VPN, Bastion or private runner is provisioned in this week.

For a future disposable deployment, record the exact resource groups and state, review a destruction plan for those resources only and obtain owner approval before destruction. Verify the AKS-managed node resource group, disks, load balancer, IPs, registry and DNS/private endpoint are gone afterwards. Do not delete the Week 4 SQL environment or other/shared resources. Stopping AKS is not equivalent to deleting all chargeable dependencies.

## References

- [AKS cluster pricing tiers](https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers)
- [AKS system node pools](https://learn.microsoft.com/azure/aks/use-system-pools)
- [Azure CNI Overlay](https://learn.microsoft.com/azure/aks/concepts-network-azure-cni-overlay)
- [Private AKS clusters](https://learn.microsoft.com/azure/aks/private-clusters)
- [ACR SKUs](https://learn.microsoft.com/azure/container-registry/container-registry-skus)
- [AKS and ACR integration](https://learn.microsoft.com/azure/aks/cluster-container-registry-integration)
- [Terraform mocked providers](https://developer.hashicorp.com/terraform/language/tests/mocking)
- [Azure Pricing Calculator](https://azure.microsoft.com/pricing/calculator/)
