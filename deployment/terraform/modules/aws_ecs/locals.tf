locals {
  container_definitions_with_logs = concat(
    [
      for c in var.container_definitions : merge(
        c,
        {
          readonlyRootFilesystem = lookup(c, "readonlyRootFilesystem", true)
          environment = concat(lookup(c, "environment", []), [
            {
              name = "DERIV_AI_ENV"
              value = var.environment
            }
          ])
          logConfiguration = {
            logDriver = "awsfirelens"
            options = {
              Name           = "datadog"
              Host           = "http-intake.logs.datadoghq.com"
              dd_service     = var.service_name
              dd_source      = c.name
              dd_message_key = "log"
              dd_tags        = join(",", [
                "service:${var.service_name}",
                "env:${var.environment}",
                "team:deriv-ai",
                "image:${c.image}",
                "cloud_provider:aws",
                "aws_region:us-east-1",
                "aws_ecs_cluster:deriv-ai-${var.environment}",
                "aws_ecs_container_name:${c.name}"
              ])
              TLS            = "on"
              provider       = "ecs"
            }
            secretOptions = [
              {
                name      = "apikey"
                valueFrom = "arn:aws:secretsmanager:us-east-1:058264144981:secret:deriv-ai/datadog-api-key-93npAV"
              }
            ]
          }
        }
      )
    ], 
    [
      {
        "essential": true,
        "image": "amazon/aws-for-fluent-bit:stable",
        "name": "log_router",
        "readonlyRootFilesystem": true,
        "firelensConfiguration": {
          "type": "fluentbit",
          "options": {
            "enable-ecs-log-metadata": "true",
            "config-file-type": "file",
            "config-file-value": "/fluent-bit/configs/parse-json.conf"
          }
        }
      }
    ]
  )
}
