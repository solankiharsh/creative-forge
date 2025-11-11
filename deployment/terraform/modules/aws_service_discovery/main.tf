resource "aws_service_discovery_service" "ecs_service_discovery" {
  name  = var.service_name
  dns_config {
    namespace_id = var.environment == "dev" ? "ns-27l4amilwmer2qsm" : "ns-vz3ujml3akr5rbe7" # NOTE: deriv-ai-dev namespace in Cloud Map
    dns_records {
      type = "A"
      ttl  = 10
    }
    routing_policy = "MULTIVALUE"
  }
  health_check_custom_config {
    failure_threshold = 1
  }

  lifecycle {
    ignore_changes  = all
    prevent_destroy = true # to make sure this is only created once
  }
}

output "registry_arn" {
  value       = aws_service_discovery_service.ecs_service_discovery.arn
  description = "ARN of the service discovery service"
}