# Developer’s guide to migrating services to ECS

# Prerequisites

- A `Dockerfile` describing your AI service or agent
- (Optional) A `docker-compose.yml` file

## Setup

### Setting up the ECS infastructure

Once the repository is created, the AWS resources will need to be set up for the project. Based on your application and its configurations in `docker-compose` or its `Dockerfile`, modify the Terraform file in `deployment/terraform/main.tf` to be based on what the application needs (its ports, secrets, whether it needs to be exposed etc) in a new feature branch.

Once done, create a pull request to merge the feature branch to `dev` . A check will be triggered in the pull request which will validate the Terraform file and ensures the configuration changes are valid.

A comment will be added under the pull request which will specify what resources will be created/updated.

Once everything is correct, you can merge the pull request. After merging the pull request, you can apply the changes to AWS by doing the following:

1. Go to `Actions`
2. Click on `Apply changes to ECS infrastructure` workflow
3. Run the workflow by clicking `Run workflow`, and leave `Branch: dev` as selection

Once done, this will create the ECR repository, development and production ECS task definitions and services in AWS which will host the application image as well as its server environment.

### Deploying the development environment

Before following this step, ensure that your project has a `Dockerfile` present, and that you have also ran the `Apply changes to ECS infrastructure` workflow

Once the ECS infastructure has been created, you can deploy the initial codebase to the development environment by doing the following:

1. Create a feature branch, e.g. `feat/init` based from the `dev` branch
2. Push the codebase to that feature branch
3. Create a pull request from the feature branch to `dev` branch
4. Once the pull request has been approved, merge the pull request and a Github Actions workflow will trigger which will build your image using the `Dockerfile` , upload it to ECR and deploy it to ECS development environment

### Deploying the production environment

To deploy to the production environment:

1. Create a pull request to merge `dev` to `master` branch
2. Once approved and merged, a Github Actions workflow will be triggered which will automatically build the image and deploy the changes to the ECS production environment

### Exposing your services

If your service has a frontend, or is something akin to a Streamlit application, then you will need to uncomment the following blocks in the Terraform file on `deployment/terraform/main.tf` (don’t forget to run the workflow `Apply changes to ECS infrastructure` after the Terraform file changes has been merged to apply the new changes to AWS):

```yaml
# TODO: Do you need to expose your service, or your service has a frontend like Streamlit? Then uncomment the block `service_discovery` below
module "service_discovery" {
  source       = "git@github.com:deriv-ai/shared-pipelines.git//terraform/modules/aws_service_discovery?ref=prod_V20250609_0"
  service_name = var.service_name
}
...
module "dev_service" {
	...
	 # Do you need to expose your service, or your service has a frontend like Streamlit? Then uncomment the line below
	 service_registry_arn     = module.service_discovery.dev_registry_arn
  ...
}

...
module "prod_service" {
	...
	 # Do you need to expose your service, or your service has a frontend like Streamlit? Then uncomment the line below
	 service_registry_arn     = module.service_discovery.prod_registry_arn
  ...
}
```

Then, you will need to reach out to an individual with Cloudflare access to add the following URLs to the Cloudflare tunnel configuration for development/production environments:

```yaml
http://<your-service-name>.deriv-ai-dev:<your-service-port>
http://<your-service-name>.deriv-ai-prod:<your-service-port>
```

For instance, if your repository name is `deriv-ai/flow-magic` (then your service name will be `flow-magic` ) and your service uses port `3000`, thus the following URLs will need to be added:

```yaml
http://flow-magic.deriv-ai-dev:3000
http://flow-magic.deriv-ai-prod:3000
```

### Setting up the AWS secrets with Secrets Manager

Secrets should be stored and managed within AWS Secrets Manager. Once the secrets have been created in Secrets Manager, you can reference the secrets within the Terraform file by:

```yaml
secrets = [
{
name      = "OPENAI_API_KEY"
valueFrom = "arn:aws:secretsmanager:us-east-1:058264144981:OPENAI_API_KEY::"
},
{
name      = "SUPABASE_KEY"
valueFrom = "arn:aws:secretsmanager:us-east-1:058264144981:SUPABASE_KEY::"
}
]
```

If the application already has code to pull from Secrets Manager, like `aws_secrets.py`, then nothing else needs to be done except ensuring that the secrets are already created in AWS.

### File-based secrets

If the secrets are required as a file (like `service-account.json` and the application does not support programmatically pulling from AWS Secrets Manager, you will need to use a **sidecar container** defined in the task definition to pull the secrets. You can use the image [`public.ecr.aws/compose-x/ecs-files-composer:latest`](http://public.ecr.aws/compose-x/ecs-files-composer:latest) for this.

For the environment variables in the sidecar container, specify `AWS_DEFAULT_REGION` as `us-east-1` , and `ECS_CONFIG_CONTENT` as the following JSON value:

```json
{
  "files": {
    "/app/secrets/service-account.json": {
      "source": {
        "Secret": { "SecretId": "deriv-ai/dev/cs-qa-analysis/service-account" }
      }
    }
  }
}
```
