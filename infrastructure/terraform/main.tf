locals {
  stem = "retail-${var.name_suffix}"
  tags = {
    project     = "retail-inventory"
    environment = "lab"
    managed_by  = "terraform"
    purpose     = "week5"
  }

  # These networks must stay disjoint, including networks added in later weeks.
  vnet_cidr     = "10.40.0.0/16"
  node_cidr     = "10.40.0.0/24"
  endpoint_cidr = "10.40.1.0/24"
  pod_cidr      = "10.244.0.0/16"
  service_cidr  = "10.240.0.0/16"
  dns_ip        = "10.240.0.10"
}

# A failed precondition stops the normal plan instead of silently turning off
# resources with count=0 (which could propose deletion of existing resources).
resource "terraform_data" "cost_guard" {
  lifecycle {
    precondition {
      condition     = var.allow_billable_deployment
      error_message = "Billable deployment is not approved. Use terraform test for a credential-free mocked plan. Review costs and obtain explicit owner approval before any live plan or apply."
    }
  }
}

resource "azurerm_resource_group" "lab" {
  name       = "rg-${local.stem}-w5"
  location   = var.location
  tags       = local.tags
  depends_on = [terraform_data.cost_guard]
}
