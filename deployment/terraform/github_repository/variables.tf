variable "github_token" {
  description = "GitHub token with repo permissions"
  type        = string
  sensitive   = true
}

variable "github_owner" {
  description = "GitHub organization or user who owns the repo"
  type        = string
}

variable "service_name" {
  description = "The name of the service"
  type        = string
}

variable "should_expose" {
  description = "Whether the service should be exposed, i.e. it has a frontend UI"
  type        = bool
  default     = false
}

variable "repository_name" {
  description = "Name of the new repository"
  type        = string
}