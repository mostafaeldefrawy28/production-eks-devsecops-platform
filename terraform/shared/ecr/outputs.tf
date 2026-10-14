output "repository_name" {
  description = "Shared ECR repository name."
  value       = module.ecr.repository_name
}

output "repository_url" {
  description = "Shared ECR repository URL for CI/CD image publishing."
  value       = module.ecr.repository_url
}

output "repository_arn" {
  description = "Shared ECR repository ARN."
  value       = module.ecr.repository_arn
}
