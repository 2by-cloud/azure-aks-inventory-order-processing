# No Azure login, subscription access or resources. All runs are mock plans.
mock_provider "azurerm" {
  override_during = plan

  mock_resource "azurerm_virtual_network" {
    defaults = {
      id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.Network/virtualNetworks/vnet-retail-demo1234"
    }
  }

  mock_resource "azurerm_network_security_group" {
    defaults = {
      id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.Network/networkSecurityGroups/nsg-retail-demo1234-aks"
    }
  }

  mock_resource "azurerm_container_registry" {
    defaults = {
      id           = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.ContainerRegistry/registries/acrretaildemo1234"
      login_server = "acrretaildemo1234.azurecr.io"
    }
  }

  mock_resource "azurerm_private_dns_zone" {
    defaults = {
      id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.Network/privateDnsZones/privatelink.azurecr.io"
    }
  }
}

override_resource {
  override_during = plan
  target          = azurerm_subnet.nodes
  values = {
    id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.Network/virtualNetworks/vnet-retail-demo1234/subnets/snet-aks"
  }
}

override_resource {
  override_during = plan
  target          = azurerm_subnet.endpoints
  values = {
    id = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.Network/virtualNetworks/vnet-retail-demo1234/subnets/snet-private-endpoints"
  }
}

override_resource {
  override_during = plan
  target          = azurerm_user_assigned_identity.control_plane
  values = {
    id           = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-retail-demo1234-aks"
    principal_id = "33333333-3333-4333-8333-333333333333"
    client_id    = "44444444-4444-4444-8444-444444444444"
  }
}

override_resource {
  override_during = plan
  target          = azurerm_user_assigned_identity.kubelet
  values = {
    id           = "/subscriptions/11111111-1111-4111-8111-111111111111/resourceGroups/rg-retail-demo1234-w5/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-retail-demo1234-kubelet"
    principal_id = "55555555-5555-4555-8555-555555555555"
    client_id    = "66666666-6666-4666-8666-666666666666"
  }
}

variables {
  subscription_id        = "11111111-1111-4111-8111-111111111111"
  admin_group_object_ids = ["22222222-2222-4222-8222-222222222222"]
  name_suffix            = "demo1234"
}

run "default_blocks_billable_plan" {
  command         = plan
  expect_failures = [terraform_data.cost_guard]
}

run "invalid_name_is_rejected" {
  command = plan
  variables {
    allow_billable_deployment = true
    name_suffix               = "INVALID-NAME"
  }
  expect_failures = [var.name_suffix]
}

run "basic_profile" {
  command = plan

  variables {
    # This opt-in applies ONLY to the mocked plan. No Azure provider calls occur.
    allow_billable_deployment = true
  }

  assert {
    condition     = azurerm_kubernetes_cluster.lab.sku_tier == "Free" && azurerm_kubernetes_cluster.lab.node_provisioning_profile[0].mode == "Manual" && azurerm_kubernetes_cluster.lab.default_node_pool[0].node_count == 2 && !azurerm_kubernetes_cluster.lab.default_node_pool[0].auto_scaling_enabled
    error_message = "The lab must use the fixed two-node Free management tier."
  }

  assert {
    condition     = azurerm_kubernetes_cluster.lab.private_cluster_enabled && !azurerm_kubernetes_cluster.lab.private_cluster_public_fqdn_enabled && !azurerm_kubernetes_cluster.lab.run_command_enabled && !azurerm_kubernetes_cluster.lab.default_node_pool[0].node_public_ip_enabled
    error_message = "AKS must not expose the API, Run Command or node IPs publicly."
  }

  assert {
    condition     = azurerm_kubernetes_cluster.lab.local_account_disabled && azurerm_kubernetes_cluster.lab.role_based_access_control_enabled && azurerm_kubernetes_cluster.lab.azure_active_directory_role_based_access_control[0].azure_rbac_enabled && azurerm_kubernetes_cluster.lab.oidc_issuer_enabled && azurerm_kubernetes_cluster.lab.workload_identity_enabled
    error_message = "Entra RBAC and workload identity prerequisites must be configured; local credentials disabled."
  }

  assert {
    condition     = azurerm_kubernetes_cluster.lab.network_profile[0].network_plugin_mode == "overlay" && azurerm_kubernetes_cluster.lab.network_profile[0].network_policy == "cilium" && azurerm_kubernetes_cluster.lab.network_profile[0].network_data_plane == "cilium"
    error_message = "Use Azure CNI Overlay with Cilium network policy enforcement."
  }

  assert {
    condition     = one(azurerm_subnet.nodes.address_prefixes) == "10.40.0.0/24" && one(azurerm_subnet.endpoints.address_prefixes) == "10.40.1.0/24" && !azurerm_subnet.nodes.default_outbound_access_enabled && !azurerm_subnet.endpoints.default_outbound_access_enabled
    error_message = "Node and endpoint subnets must remain separate; no implicit public egress."
  }

  assert {
    condition     = azurerm_container_registry.lab.sku == "Basic" && azurerm_container_registry.lab.role_assignment_mode == "LegacyRegistryPermissions" && !azurerm_container_registry.lab.admin_enabled && azurerm_container_registry.lab.public_network_access_enabled && length(azurerm_private_endpoint.registry) == 0
    error_message = "Basic profile uses authenticated public ACR without the admin account or Private Link."
  }

  assert {
    condition     = azurerm_role_assignment.kubelet_acr_pull.role_definition_name == "AcrPull" && azurerm_role_assignment.kubelet_acr_pull.scope == azurerm_container_registry.lab.id && azurerm_role_assignment.kubelet_acr_pull.principal_id == azurerm_user_assigned_identity.kubelet.principal_id
    error_message = "Only the kubelet identity gets pull access scoped to this ACR."
  }

  assert {
    condition     = azurerm_role_assignment.cluster_network.scope == azurerm_virtual_network.lab.id && azurerm_role_assignment.kubelet_operator.scope == azurerm_user_assigned_identity.kubelet.id
    error_message = "Control-plane permissions must remain scoped to the dedicated network and kubelet identity."
  }
}

run "private_registry_profile" {
  command = plan

  variables {
    allow_billable_deployment = true
    private_registry          = true
  }

  assert {
    condition     = azurerm_container_registry.lab.sku == "Premium" && azurerm_container_registry.lab.role_assignment_mode == "LegacyRegistryPermissions" && !azurerm_container_registry.lab.public_network_access_enabled && !azurerm_container_registry.lab.admin_enabled
    error_message = "Private registry profile must use Premium SKU, disable public access and disable admin."
  }

  assert {
    condition     = length(azurerm_private_endpoint.registry) == 1 && azurerm_private_endpoint.registry[0].subnet_id == azurerm_subnet.endpoints.id
    error_message = "Private Link must be placed in the dedicated endpoint subnet."
  }

  assert {
    condition     = azurerm_private_dns_zone.registry[0].name == "privatelink.azurecr.io" && azurerm_private_dns_zone_virtual_network_link.registry[0].virtual_network_id == azurerm_virtual_network.lab.id
    error_message = "ACR Private Link requires a linked private DNS zone."
  }
}
