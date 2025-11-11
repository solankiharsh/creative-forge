variable "service_name" {
  description = "Service name, e.g. my-api"
  type        = string
}

variable "environment" {
  description = "Environment name, e.g. dev"
  type        = string
}

variable "container_name" {
  description = "Container names, e.g. frontend/backend"
  type        = string
}