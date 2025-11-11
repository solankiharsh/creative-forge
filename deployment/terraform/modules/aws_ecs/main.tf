resource "aws_ecs_task_definition" "task_def" {
  family                   = "deriv-ai-${var.environment}-${var.service_name}-task-definition"
  cpu                      = var.cpu
  memory                   = var.memory
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  execution_role_arn       = "arn:aws:iam::058264144981:role/deriv-ai-ecs-task-execution-default-role"
  task_role_arn            = var.task_role_arn
  skip_destroy             = true

  container_definitions = jsonencode(local.container_definitions_with_logs)

  ephemeral_storage {
    size_in_gib = var.ephemeral_storage.size_in_gib
  }

  dynamic "volume" {
    for_each = var.volumes

    content {
      name = volume.value.name
      # Configure other volume properties based on volume.value
      # Example for host_path:
      host_path = volume.value.host_path

      dynamic "efs_volume_configuration" {
        for_each = try(volume.value.efs_volume_configuration, null) != null ? [volume.value.efs_volume_configuration] : []
        content {
          file_system_id = efs_volume_configuration.value.file_system_id
          root_directory = efs_volume_configuration.value.root_directory
          transit_encryption      = "ENABLED"
        }
      }
    }
  }

  tags = {
    environment = var.environment
  }
}

module "service_discovery" {
  count = var.should_expose ? 1 : 0
  source = "../aws_service_discovery"
  service_name = var.service_name
  environment = var.environment
}

resource "aws_ecs_service" "svc" {
  name                   = "${var.service_name}-service"
  cluster                = "deriv-ai-${var.environment}"
  desired_count          = var.service_count
  enable_execute_command = true
  launch_type            = "FARGATE"
  task_definition        = aws_ecs_task_definition.task_def.arn

  lifecycle {
    prevent_destroy = true
    # ignore_changes = [task_definition]
  }

  network_configuration {
    assign_public_ip = false
    security_groups  = ["sg-07538397e391dfc8e"]
    subnets          = ["subnet-0edee2bf83ded5e6c"] # us-east-1a private subnet
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = false
  }

  deployment_maximum_percent         = 200
  deployment_minimum_healthy_percent = 100

  deployment_controller {
    type = "ECS"
  }
  dynamic "service_registries" {
    for_each = var.should_expose ? (length(module.service_discovery) > 0 ? [1] : []) : []
    content {
      registry_arn = module.service_discovery[0].registry_arn
    }
  }

  tags = {
    environment = var.environment
  }
}