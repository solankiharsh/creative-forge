# DO NOT CHANGE THIS FILE
variable "service_name" {
  type        = string
  description = "The name of the service to build and deploy"
  default     = "my-slack-bot"
}

variable "images" {
  type        = string
  description = "The image to use for the service"
  default     = "{'frontend': 'public.ecr.aws/docker/library/httpd:latest' }"
}


variable "should_expose" {
  type        = bool
  description = "Whether the service should be exposed"
  default     = false
}
