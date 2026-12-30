output "resource_group_name" {
  value = azurerm_resource_group.lab.name
}

output "aks_name" {
  value = azurerm_kubernetes_cluster.lab.name
}

output "acr_login_server" {
  value = azurerm_container_registry.lab.login_server
}

output "aks_private_fqdn" {
  value     = azurerm_kubernetes_cluster.lab.private_fqdn
  sensitive = true
}

output "aks_oidc_issuer_url" {
  value     = azurerm_kubernetes_cluster.lab.oidc_issuer_url
  sensitive = true
}

output "network_ranges" {
  value = {
    vnet      = local.vnet_cidr
    nodes     = local.node_cidr
    endpoints = local.endpoint_cidr
    pods      = local.pod_cidr
    services  = local.service_cidr
    dns       = local.dns_ip
  }
}
