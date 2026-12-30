resource "azurerm_container_registry" "lab" {
  name                          = "acrretail${var.name_suffix}"
  resource_group_name           = azurerm_resource_group.lab.name
  location                      = azurerm_resource_group.lab.location
  sku                           = var.private_registry ? "Premium" : "Basic"
  admin_enabled                 = false
  public_network_access_enabled = !var.private_registry
  role_assignment_mode          = "LegacyRegistryPermissions"
  network_rule_bypass_option    = var.private_registry ? "None" : null
  tags                          = local.tags
}

# Optional secure profile. It is not created by the Basic profile, and neither
# profile is free. Private DNS resolves both registry and regional data records.
resource "azurerm_private_dns_zone" "registry" {
  count               = var.private_registry ? 1 : 0
  name                = "privatelink.azurecr.io"
  resource_group_name = azurerm_resource_group.lab.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "registry" {
  count                 = var.private_registry ? 1 : 0
  name                  = "link-${local.stem}-acr"
  resource_group_name   = azurerm_resource_group.lab.name
  private_dns_zone_name = azurerm_private_dns_zone.registry[0].name
  virtual_network_id    = azurerm_virtual_network.lab.id
  registration_enabled  = false
  tags                  = local.tags
}

resource "azurerm_private_endpoint" "registry" {
  count               = var.private_registry ? 1 : 0
  name                = "pe-${local.stem}-acr"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  subnet_id           = azurerm_subnet.endpoints.id
  tags                = local.tags

  private_service_connection {
    name                           = "acr"
    private_connection_resource_id = azurerm_container_registry.lab.id
    is_manual_connection           = false
    subresource_names              = ["registry"]
  }

  private_dns_zone_group {
    name                 = "acr"
    private_dns_zone_ids = [azurerm_private_dns_zone.registry[0].id]
  }
}
