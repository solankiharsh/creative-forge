terraform {
  required_providers {
    github = {
      source  = "integrations/github"
      version = ">= 6.6.0"
    }
  }
}

provider "github" {
  token = var.github_token
  owner = var.github_owner
}

resource "github_repository" "repo" {
  name      = var.repository_name
  private   = true
  auto_init = true
  template {
    owner      = var.github_owner
    repository = "ci-cd-template"
  }

  lifecycle {
    prevent_destroy = true # to make sure this is only created once
  }
}

resource "github_actions_variable" "service_name" {
  repository    = github_repository.repo.name
  variable_name = "SERVICE_NAME"
  value         = var.service_name
  depends_on = [
    github_branch.dev
  ]

  lifecycle {
    prevent_destroy = true # to make sure this is only created once
  }
}

resource "github_actions_variable" "should_expose" {
  repository    = github_repository.repo.name
  variable_name = "SHOULD_EXPOSE"
  value         = var.should_expose
  depends_on = [
    github_branch.dev
  ]

  lifecycle {
    prevent_destroy = true # to make sure this is only created once
  }
}

resource "github_branch_protection" "master_protection" {
  repository_id = github_repository.repo.node_id
  pattern       = "master"

  required_status_checks {
    strict   = true        # Require branches to be up to date before merging
    contexts = []          # You can add status check contexts here if needed
  }

  required_pull_request_reviews {
    require_code_owner_reviews      = false
    required_approving_review_count = 1
  }

  restrict_pushes {
    push_allowances = [
      "deriv-ai/admin-ai"
    ]
  }

  depends_on = [
    github_branch.dev
  ]
}

data "github_team" "admin_team" {
  slug = "admin-ai"
}

resource "github_team_repository" "admin_repo" {
  team_id    = data.github_team.admin_team.id
  repository = github_repository.repo.name
  permission = "admin"

  depends_on = [
     github_repository.repo
  ]
}

data "github_team" "write_team" {
  slug = "write-applied-ai"
}

resource "github_team_repository" "write_repo" {
  team_id    = data.github_team.write_team.id
  repository = github_repository.repo.name
  permission = "push"

  depends_on = [
     github_repository.repo
  ]
}
