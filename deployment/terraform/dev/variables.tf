# DO NOT CHANGE THIS FILE
variable "service_name" {
  type        = string
  description = "The name of the service to build and deploy"
  default     = "creative-forge"
}

variable "images" {
  type        = string
  description = "The image to use for the service"
  default     = "{\"app\": \"058264144981.dkr.ecr.us-east-1.amazonaws.com/dev-creative-forge-app:latest\"}"
}

variable "should_expose" {
  type        = bool
  description = "Whether the service should be exposed"
  default     = true
}

variable "service_names" {
  type        = list(string)
  description = "The names of the services to build and deploy"
  default     = ["app"]
}
