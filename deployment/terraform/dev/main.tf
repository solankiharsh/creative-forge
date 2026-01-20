# DO NOT CHANGE THIS BLOCK
provider "aws" {
  region = "us-east-1"
  default_tags {
    tags = {
      organization = "deriv-ai"
    }
  }
}
# DO NOT CHANGE THIS BLOCK
terraform {
  required_version = ">= 1.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 4.0"
    }
  }

  backend "s3" {
    bucket = "deriv-ai-terraform-state"
    region = "us-east-1"            
  }
}


locals {
  images = jsondecode(var.images)
  # TODO put secret arn here
  secret_arn = "arn:aws:secretsmanager:us-east-1:058264144981:secret:deriv-ai/dev/creative-forge-fH3c5u"
}

# replace with real name
# ecr_service_name should match the service name in docker-compose.yml
module "ecr_app" {
  source = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_ecr?ref=prod_v20250624_0"
  # DO NOT CHANGE THIS
  environment = "dev"
  # DO NOT CHANGE THIS
  service_name = var.service_name
  # replace with service name in docker-compose.yml if you have multi service in docker-compose.yml
  container_name = "app"
}

module "dev_service" {
  source                   = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_ecs?ref=prod_v20250624_0"
  service_name             = var.service_name
  environment              = "dev"
  service_count            = 1
  cpu                      = "2048"
  memory                   = "4096"
  task_role_arn            = "arn:aws:iam::058264144981:role/deriv-ai-ecs-task-role"
  should_expose            = var.should_expose
  
  # Add volumes for persistent storage of generated files
  volumes = [
    {
      name = "creative-forge-user-data"
    }
  ]
  
  container_definitions    = [
    {
      name      = "app"
      image     = local.images["app"]
      essential = true
      readonlyRootFilesystem = false

      # Add health check - make sure the syntax is correct
      healthCheck = {
        command     = ["CMD-SHELL", "curl -f http://localhost:8080/health || exit 1"]
        interval    = 30
        timeout     = 5
        retries     = 3
        startPeriod = 60
      }

      # Configure ports for app service
      portMappings = [
        {
          containerPort = 8080
          hostPort      = 8080
        }
      ],
      dependsOn = []

      # Add mount points for persistent storage
      mountPoints = [
        {
          sourceVolume  = "creative-forge-user-data"
          containerPath = "/app/user_data"
        }
      ]

      # Static environment variables for app
      environment = [
        {
          name = "NODE_ENV"
          value = "production"
        },
        {
          name = "PORT"
          value = "8080"
        },
        {
          name = "HOST"
          value = "0.0.0.0"
        },
        {
          name = "USER_DATA_DIR"
          value = "/app/user_data"
        },
        {
          name = "CONFIG_PATH"
          value = "/app/user_data/config.toml"
        },
        {
          name = "VITE_BASE_API_URL"
          value = "https://creative-forge-dev.deriv.ai"
        },
        {
          name = "CORS_ORIGINS"
          value = "https://creative-forge-dev.deriv.ai,http://localhost:5174,http://localhost:3000"
        },
        {
          name = "DATABASE_TYPE"
          value = "supabase"
        },
        {
          name = "DATABASE_ORM"
          value = "raw"
        }
      ],

      # Secrets for app - Updated to include all API keys expected by env_config_service
      secrets = [
        for secret_name in [
          "OPENAI_API_KEY", 
          "OPENAI_BASE_URL", 
          "GOOGLE_API_KEY", 
          "LITELLM_API_KEY", 
          "LITELLM_BASE_URL", 
          "ANTHROPIC_API_KEY", 
          "RECRAFT_API_KEY",
          "FREEPIK_API_KEY",
          "REPLICATE_API_KEY",  # Replicate API key for Qwen Image and Recraft v3 models
          "DISCORD_MIDJOURNEY_BOT_TOKEN",
          "DISCORD_MIDJOURNEY_APPLICATION_ID", 
          "DISCORD_MIDJOURNEY_CHANNEL_ID",
          "DISCORD_MIDJOURNEY_GUILD_ID",
          "COMFYUI_URL",
          "COMFYUI_API_KEY",
          "OLLAMA_URL", 
          "OLLAMA_API_KEY",
          "LANGFUSE_PUBLIC_KEY",
          "LANGFUSE_SECRET_KEY", 
          "LANGFUSE_HOST",
          "PROMPT_MODE",
          "DATABASE_URL",
          "VITE_SUPABASE_URL",
          "VITE_SUPABASE_ANON_KEY",
          "SUPABASE_SERVICE_ROLE_KEY",  # 🔒 Secure backend uploads (never exposed to frontend)
          "SUPABASE_STORAGE_BUCKET",  # Bucket name for Supabase Storage
          "TAVILY_API_KEY"  # Tavily API key for web search functionality
        ] : {
          name      = secret_name
          valueFrom = "${local.secret_arn}:${secret_name}::"
        }
      ],
    }
  ]
}

# Make sure your AWS Secrets Manager contains these keys:
# Core AI Provider Keys:
# OPENAI_API_KEY
# OPENAI_BASE_URL
# GOOGLE_API_KEY
# ANTHROPIC_API_KEY
# RECRAFT_API_KEY
# FREEPIK_API_KEY
# LITELLM_API_KEY
# LITELLM_BASE_URL
# 
# Discord Midjourney Keys:
# DISCORD_MIDJOURNEY_BOT_TOKEN
# DISCORD_MIDJOURNEY_APPLICATION_ID
# DISCORD_MIDJOURNEY_CHANNEL_ID
# DISCORD_MIDJOURNEY_GUILD_ID
#
# ComfyUI Keys:
# COMFYUI_URL
# COMFYUI_API_KEY
#
# Ollama Keys:
# OLLAMA_URL
# OLLAMA_API_KEY
#
# Langfuse Keys:
# LANGFUSE_PUBLIC_KEY
# LANGFUSE_SECRET_KEY
# LANGFUSE_HOST
# PROMPT_MODE
#
# Database/Supabase Keys:
# DATABASE_URL
# VITE_SUPABASE_URL
# VITE_SUPABASE_ANON_KEY
# SUPABASE_SERVICE_ROLE_KEY
# SUPABASE_STORAGE_BUCKET
#
# Web Search Keys:
# TAVILY_API_KEY
#
# Replicate Keys:
# REPLICATE_API_KEY

