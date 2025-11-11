resource "aws_efs_file_system" "efs_system" {
  lifecycle_policy {
    transition_to_ia = "AFTER_30_DAYS"
  }
  tags = {
    Name = "deriv-ai-${var.environment}-${var.service_name}-efs"
  }

  lifecycle {
    ignore_changes  = all
    prevent_destroy = true # to make sure this is only created once
  }
}

resource "aws_efs_mount_target" "efs_mount_target" {
  file_system_id  = aws_efs_file_system.efs_system.id
  subnet_id       = "subnet-0edee2bf83ded5e6c"
  security_groups = ["sg-07538397e391dfc8e"]

    lifecycle {
    ignore_changes  = all
    prevent_destroy = true # to make sure this is only created once
  }

  depends_on = [aws_efs_file_system.efs_system]
}


output "efs_file_system_id" {
  value       = aws_efs_file_system.efs_system.id
  description = "ID of the EFS file system"
}