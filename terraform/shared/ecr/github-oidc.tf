variable "github_oidc_provider_arn" {
  description = "Existing GitHub OIDC provider ARN. Null disables the publisher role."
  type        = string
  default     = null
}
variable "github_oidc_subjects" {
  description = "Exact repository/environment sub claims, including immutable IDs if enabled. No wildcards."
  type        = set(string)
  default     = []
  validation {
    condition     = alltrue([for sub in var.github_oidc_subjects : startswith(sub, "repo:") && !strcontains(sub, "*") && can(regex(":environment:(staging|prod)$", sub))])
    error_message = "Supply exact GitHub repo environment subjects for staging/prod."
  }
}
data "aws_iam_policy_document" "github_trust" {
  count = var.github_oidc_provider_arn == null ? 0 : 1
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [var.github_oidc_provider_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = var.github_oidc_subjects
    }
  }
}
resource "aws_iam_role" "github_publisher" {
  count              = var.github_oidc_provider_arn == null ? 0 : 1
  name               = "${var.project_name}-github-ecr-publisher"
  assume_role_policy = data.aws_iam_policy_document.github_trust[0].json
  lifecycle {
    precondition {
      condition     = length(var.github_oidc_subjects) > 0
      error_message = "OIDC requires at least one exact protected environment subject."
    }
  }
}
data "aws_iam_policy_document" "github_ecr" {
  statement {
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }
  statement {
    actions   = ["ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:DescribeImages"]
    resources = [module.ecr.repository_arn]
  }
}
resource "aws_iam_role_policy" "github_publisher" {
  count  = var.github_oidc_provider_arn == null ? 0 : 1
  role   = aws_iam_role.github_publisher[0].id
  policy = data.aws_iam_policy_document.github_ecr.json
}
output "github_publisher_role_arn" {
  value = try(aws_iam_role.github_publisher[0].arn, null)
}
