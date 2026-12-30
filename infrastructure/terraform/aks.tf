resource "azurerm_kubernetes_cluster" "lab" {
  name                                = "aks-${local.stem}"
  location                            = azurerm_resource_group.lab.location
  resource_group_name                 = azurerm_resource_group.lab.name
  dns_prefix                          = local.stem
  kubernetes_version                  = var.kubernetes_version
  sku_tier                            = "Free"
  private_cluster_enabled             = true
  private_cluster_public_fqdn_enabled = false
  private_dns_zone_id                 = "System"
  local_account_disabled              = true
  role_based_access_control_enabled   = true
  oidc_issuer_enabled                 = true
  workload_identity_enabled           = true
  run_command_enabled                 = false
  tags                                = local.tags

  azure_active_directory_role_based_access_control {
    azure_rbac_enabled     = true
    admin_group_object_ids = var.admin_group_object_ids
  }

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.control_plane.id]
  }

  kubelet_identity {
    client_id                 = azurerm_user_assigned_identity.kubelet.client_id
    object_id                 = azurerm_user_assigned_identity.kubelet.principal_id
    user_assigned_identity_id = azurerm_user_assigned_identity.kubelet.id
  }

  node_provisioning_profile {
    mode = "Manual"
  }

  # Small fixed system pool for a disposable non-production lab.
  # Workloads share it initially; production needs a separate user pool.
  default_node_pool {
    name                        = "system"
    vm_size                     = "Standard_D4s_v5"
    node_count                  = 2
    vnet_subnet_id              = azurerm_subnet.nodes.id
    max_pods                    = 30
    node_public_ip_enabled      = false
    auto_scaling_enabled        = false
    os_disk_size_gb             = 64
    os_disk_type                = "Managed"
    os_sku                      = "Ubuntu"
    temporary_name_for_rotation = "systmp"
    upgrade_settings {
      max_surge = "1"
    }
  }

  network_profile {
    network_plugin      = "azure"
    network_plugin_mode = "overlay"
    network_data_plane  = "cilium"
    network_policy      = "cilium"
    pod_cidr            = local.pod_cidr
    service_cidr        = local.service_cidr
    dns_service_ip      = local.dns_ip
    load_balancer_sku   = "standard"
    outbound_type       = "loadBalancer"
  }

  depends_on = [
    azurerm_role_assignment.cluster_network,
    azurerm_role_assignment.kubelet_operator,
    azurerm_role_assignment.kubelet_acr_pull,
    azurerm_subnet_network_security_group_association.nodes,
  ]
}
