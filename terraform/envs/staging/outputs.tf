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
