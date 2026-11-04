output "cluster_name" {
  description = "EKS cluster name."
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "EKS cluster endpoint."
  value       = module.eks.cluster_endpoint
}

output "alb_controller_role_arn" {
  description = "AWS Load Balancer Controller IRSA role ARN."
  value       = module.iam.alb_controller_role_arn
}

output "ebs_csi_role_arn" {
  description = "Amazon EBS CSI driver IRSA role ARN."
  value       = module.ebs_csi.role_arn
}

output "kubectl_update_command" {
  description = "Command to update kubeconfig for this cluster."
  value       = "aws eks update-kubeconfig --region ${var.aws_region} --name ${module.eks.cluster_name}"
}

output "database" {
  description = "Non-secret connection/bootstrap metadata, null when disabled."
  value = var.enable_database ? {
    host                   = module.database[0].host
    port                   = 5432
    name                   = "platform"
    jdbc_url               = "jdbc:postgresql://${module.database[0].host}:5432/platform?sslmode=verify-full&sslrootcert=/etc/rds-ca/global-bundle.pem&currentSchema=platform"
    application_secret_arn = module.database[0].application_secret_arn
    secrets_role_arn       = module.database[0].secrets_role_arn
    master_secret_arn      = module.database[0].master_secret_arn
  } : null
}
output "private_subnet_cidrs" {
  description = "Workload DB egress CIDRs and optional ALB subnet source CIDRs."
  value       = var.private_subnets
}
output "public_subnet_cidrs" {
  description = "Internet-facing ALB subnet source CIDRs."
  value       = var.public_subnets
}
