# Deriv AI application template

This repository was bootstrapped from [Deriv AI application template](https://github.com/deriv-ai/ci-cd-template).

# Pre-setup

If this is your first time setting up the repository, you will need to setup the AWS environment. Based on your application and its configurations in `docker-compose` or its `Dockerfile`, modify the Terraform file in `deployment/terraform/main.tf` to be based on what the application needs (its ports, secrets, whether it needs to be exposed etc) in a new feature branch.

Once done, create a pull request to merge the feature branch to `dev` . A check will be triggered in the pull request which will validate the Terraform file and ensures the configuration changes are valid.

A comment will be added under the pull request which will specify what resources will be created/updated.

Once everything is correct, you can merge the pull request. After merging the pull request, you can apply the changes to AWS by doing the following:

1. Go to `Actions`
2. Click on `Apply changes to ECS infrastructure` workflow
3. Run the workflow by clicking `Run workflow`, and leave `Branch: dev` as selection

Once done, this will create the ECR repository, development and production ECS task definitions and services in AWS which will host the application image as well as its server environment.

# Setup

Migrate your application codebase to this template repository. By default, a `dev` branch and `master` branch are created.

Once done, create a pull request to merge the feature branch to `dev` . A check will be triggered in the pull request which will validate the Terraform file and ensures the configuration changes are valid.

A comment will be added under the pull request which will specify what resources will be created/updated.

Create a feature branch and merge your initial codebase there. Once done, create a pull request from your feature branch to the `dev` branch, and once your pull request is approved, merge the changes to the `dev` branch. This will trigger a Github Actions workflow `build_and_deploy_dev.yaml` to deploy your application to the development environment in AWS.

Once you are ready to deploy to production, merge your application code to the `master` branch with a pull request from the `dev` branch, which will deploy your application to the production environment in AWS.

You can monitor the deployment status of your application in the `Actions` tab of your repository.

# Folder Structure

### `deployment/terraform/main.tf`

This contains the infrastructure code for the development environment in Terraform configuration.

If you wish to make changes to your application infastructure (e.g. new ports, environment variables, commands, scaling, etc), you can do so by configuring the infastructure code in the `deployment/environments/dev` folder, which contains the code for the development environment in Terraform configuration.

When you make changes to any of the files within this folder `deployment/terraform/*` and a pull request is created and merged to the `master` branch only, the changes will be applied to the AWS environment in AWS.
