# ECR Repository
resource "aws_ecr_repository" "ecr_repository" {
  name                 = "deriv-ai/${var.environment}/${var.service_name}/${var.container_name}"
  image_tag_mutability = "MUTABLE"                      # DO NOT CHANGE THIS

  lifecycle {
    ignore_changes  = all
    prevent_destroy = true # to make sure this is only created once
  }
}