# Week 5 — Planned infrastructure topology

This is the target of the Terraform module, not a deployed environment. The two ACR profiles are alternatives.

```mermaid
flowchart TB
    Operator["Authorized operator / future private runner"]
    Entra["Microsoft Entra ID"]
    subgraph RG["Dedicated Week 5 resource group — Sweden Central"]
        subgraph VNet["VNet 10.40.0.0/16"]
            subgraph Nodes["AKS subnet 10.40.0.0/24 + NSG"]
                VM["2 Linux system nodes<br/>no node public IPs"]
                Pods["Cilium / Azure CNI Overlay<br/>pod CIDR 10.244.0.0/16"]
                VM --> Pods
            end
            subgraph Endpoints["Private endpoint subnet 10.40.1.0/24"]
                PE["Optional ACR Private Endpoint"]
            end
        end
        DNS["Optional ACR Private DNS zone"]
        Basic["Basic ACR<br/>authenticated public endpoint"]
        Premium["Premium ACR<br/>public access disabled"]
        CP["AKS private API<br/>Free management tier"]
        Kubelet["Kubelet managed identity<br/>AcrPull scoped to registry"]
        Control["Control-plane managed identity"]
    end
    Operator -->|"Existing approved private path required"| CP
    Entra -->|"Entra RBAC"| CP
    CP --> VM
    Control -->|"Network Contributor (VNet)"| VNet
    Control -->|"Managed Identity Operator"| Kubelet
    Kubelet -->|"AcrPull"| Basic
    Kubelet -.->|"Alternative private profile"| Premium
    Pods -->|"TLS over explicit LB outbound"| Basic
    Pods -.-> PE
    PE -.-> Premium
    DNS -.-> VNet
    CP -.->|"System-managed private DNS"| VNet
```

| Address space | Purpose |
|---|---|
| 10.40.0.0/16 | Dedicated VNet |
| 10.40.0.0/24 | AKS nodes |
| 10.40.1.0/24 | Private endpoints |
| 10.244.0.0/16 | Overlay pods (not VNet-subnet addresses) |
| 10.240.0.0/16 | Kubernetes service virtual IPs |
| 10.240.0.10 | Kubernetes DNS service IP |

The ranges do not overlap except for the intentionally contained VNet subnets. Check for conflicts with the user's existing networks before any deployment or peering. The overlay avoids assigning VNet IPs to every pod; it does not eliminate planning for node IPs, upgrade surge or pod routing.

The AKS Standard load balancer is used for explicit outbound Internet connectivity and has a cost despite the Free control plane tier. No public ingress or application LoadBalancer service is declared. Default NSG rules are not workload isolation; namespace policies, egress controls and workload identities are next steps.

The optional private ACR profile uses an ACR private DNS zone and VNet link. AKS uses its own system-managed private DNS zone. The Week 4 Azure SQL lab remains separate; Event Hubs, Key Vault, SQL production connectivity and monitoring are not provisioned here.
