variable "environment" {
  description = "Environment (dev or prod)"
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "Allowed environments are \"dev\" or \"prod\"."
  }
}

variable "service_count" {
  description = "The number of services to run"
  type        = number
  default     = 1
}

variable "should_expose" {
  description = "Whether the service should be exposed to the public internet"
  type        = bool
  default     = false
}

variable "container_definitions" {
  description = "Container definitions"
  type        = any
}

variable "task_role_arn" {
  description = "Task role ARN"
  type        = string
  default     = "arn:aws:iam::058264144981:role/deriv-ai-ecs-task-role"
}

variable "service_name" {
  description = "Service name, e.g. my-api"
  type        = string
}
# Optional variables for task
variable "cpu" {
  type    = string
  default = "256"
}
variable "memory" {
  type    = string
  default = "512"
}

variable "container_env_vars" {
  description = "List of environment variable maps for container"
  type        = list(map(string))
  default     = []
}



variable "volumes" {
  type = list(object({
    name = string
    host_path = optional(string) # Or other volume configuration like docker_volume_configuration, efs_volume_configuration, etc.
    # Add other relevant volume parameters as needed
    efs_volume_configuration = optional(object({
      file_system_id = string
      root_directory = string
    }))
  }))
  default = [] # Default to an empty list
}


variable "ephemeral_storage" {
  type = object({
    size_in_gib = number
  })
  default = {
    size_in_gib = 21
  }
}