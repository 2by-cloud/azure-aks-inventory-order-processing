variable "subscription_id" {
  description = "Target subscription UUID. Set locally, never commit account identifiers."
  type        = string
  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "Supply a subscription UUID."
  }
}

variable "location" {
  description = "Azure region; verify capacity, service availability and pricing before any live plan."
  type        = string
  default     = "swedencentral"
}

variable "name_suffix" {
  description = "Lowercase alphanumeric environment suffix. Choose a globally unique value for ACR."
  type        = string
  validation {
    condition     = can(regex("^[a-z0-9]{6,12}$", var.name_suffix))
    error_message = "Use 6-12 lowercase letters or digits."
  }
}

variable "admin_group_object_ids" {
  description = "Existing Microsoft Entra security group object IDs authorized to administer this lab cluster."
  type        = list(string)
  validation {
    condition     = length(var.admin_group_object_ids) > 0 && alltrue([for id in var.admin_group_object_ids : can(regex("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", id))])
    error_message = "Supply at least one existing Entra security group UUID."
  }
}

variable "allow_billable_deployment" {
  description = "Explicit cost approval. False blocks a normal plan/apply; true is not a spending cap."
  type        = bool
  default     = false
}

variable "private_registry" {
  description = "Enable Premium ACR and Private Link instead of Basic ACR's authenticated public endpoint. Adds cost."
  type        = bool
  default     = false
}

variable "kubernetes_version" {
  description = "Optional supported version obtained from az aks get-versions. Null uses the regional AKS default."
  type        = string
  default     = null
}
