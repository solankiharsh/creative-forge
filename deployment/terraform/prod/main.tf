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
  # IMPORTANT: Set this to your AWS Secrets Manager ARN for prod environment
  # Format: arn:aws:secretsmanager:us-east-1:058264144981:secret:deriv-ai/prod/creative-forge-XXXXXX
  # To get the ARN:
  # 1. Go to AWS Secrets Manager Console
  # 2. Find or create secret named: deriv-ai/prod/creative-forge
  # 3. Copy the full ARN from the secret details page
  # 4. Replace the empty string below with the ARN
  secret_arn = "arn:aws:secretsmanager:us-east-1:058264144981:secret:deriv-ai/prod/creative-forge-X6iTms"  # ⚠️ REQUIRED: Set this before deploying!
}

# replace with real name
# ecr_service_name should match the service name in docker-compose.yml
module "ecr_app" {
  source = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_ecr?ref=prod_v20250624_0"
  # DO NOT CHANGE THIS
  environment = "prod"
  # DO NOT CHANGE THIS
  service_name = var.service_name
  # replace with service name in docker-compose.yml if you have multi service in docker-compose.yml
  container_name = "app"
}

# You can add more ECR modules for additional services if needed
# module "ecr_backend" {
#   source = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_ecr?ref=prod_v20250624_0"
#   environment = "prod"
#   service_name = var.service_name
#   container_name = "backend"
# }

# TODO: If you need EFS
# module "prod_efs" {
#   source = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_efs?ref=prod_v20250624_0"
#   service_name = var.service_name # DO NOT CHANGE THIS
#   environment  = "prod" # DO NOT CHANGE THIS
# }

module "prod_service" {
  source                   = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_ecs?ref=prod_v20250624_0" # DO NOT CHANGE THIS
  service_name             = var.service_name  # DO NOT CHANGE THIS
  environment              = "prod"  # DO NOT CHANGE THIS
  service_count            = 1 # TODO: If you need to scale your service, change this to the number of instances you want to spawn
  cpu                      = "1024" # TODO: Adjust this based on your service's CPU requirements
  memory                   = "2048" # TODO: Adjust this based on your service's memory requirements
  task_role_arn            = "arn:aws:iam::058264144981:role/deriv-ai-ecs-task-role" # TODO: Change this only if your service requires a different IAM role, otherwise keep it as is
  should_expose            = var.should_expose
  # TODO: If your application needs persistence
  # volumes                = [
  #   {
  #     name = "app-data"
  #     # NOTE: If you need to use EFS, uncomment the below block and configure it
  #     # efs_volume_configuration = {
  #     #   file_system_id = module.prod_efs.efs_file_system_id
  #     #   transit_encryption = "ENABLED" # enable if you want to use encryption in transit
  #     # }
  #   }
  # ]
  container_definitions    = [
    {
      # replace with service name  in docker-compose.yml
      name      = "app"
      image     = local.images["app"] # replace it with service name in docker-compose.yml
      essential = true # DO NOT CHANGE THIS
      # NOTE: Main container may need to write to volumes, non-main containers will by default be read-only
      # TODO: Change this only if necessary, if your application does not write to volumes
      readonlyRootFilesystem = false

      # TODO: Configure this based on your application if there is a command attribute in your docker-compose file
      # command = ["/bin/sh", "-c", "echo '<h1>Hello World</h1>'"]

      # TODO: Configure entrypoint if there is an entrypoint attribute in your docker-compose file
      # entrypoint = ["/bin/sh", "-c", "echo '<h1>Hello World</h1>'"]

      # TODO: Configure this based on what ports your applications are listening/exposing
      portMappings = [
        {
          containerPort = 8080
          hostPort      = 8080
        }
      ]
      # Add dependency if necessary
      dependsOn = [ ] 

      # Static environment variables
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
          value = "./server/user_data"
        },
        {
          name = "CONFIG_PATH"
          value = "./server/user_data/config.toml"
        },
        {
          name = "VITE_BASE_API_URL"
          value = "https://creative-forge.deriv.ai"
        },
        {
          name = "CORS_ORIGINS"
          value = "https://creative-forge.deriv.ai,http://localhost:5174,http://localhost:3000"
        },
        {
          name = "DATABASE_TYPE"
          value = "supabase"
        },
        {
          name = "DATABASE_ORM"
          value = "raw"
        }
      ]

      # TODO: If your application has healtchecks
      # healthCheck = {
      #   command    = ["CMD-SHELL", "wget --no-verbose --tries=1 --spider http://localhost:8080 || exit 1"]
      #   interval    = 30
      #   timeout     = 10
      #   retries     = 5
      #   startPeriod = 60
      # }

      # TODO: If your application needs to write to volumes, uncomment the volumes section and add the volume name
      # mountPoints = [
      #   # {
      #   #   sourceVolume  = "app-data" # replace with the volume name you defined in volumes
      #   #   containerPath = "/app/data" # replace with the path in the container where you want to mount the volume
      #   # }
      # ]

      # TODO: Add secrets from Secrets Manager using ARN if the application does not have aws_secrets.py file
      # NOTE: When you add secrets, it needs to be in the format ARN_FOR_YOUR_SECRET_IN_SECRETS_MANAGER:SECRET_NAME::
      # NOTE: Don't forget the :: at the end of the ARN
      # NOTE: Uncomment and configure the secrets below once you have the proper secret ARN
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
      ]
    }

    # # add more containers here if needed
    # # the schema of each container definition must be the same as above
    # {
    #   # replace with service name  in docker-compose.yml
    #   name      = "backend"
    #   image     = local.images["backend"] # replace it with service name in docker-compose.yml
    #   essential = true # DO NOT CHANGE THIS
    #   readonlyRootFilesystem = false
    #   portMappings = [
    #     {
    #       containerPort = 8081
    #       hostPort      = 8081
    #     }
    #   ]
    #   # Add dependency on Redis container
    #   dependsOn = [] 
    # }
  ]
}

