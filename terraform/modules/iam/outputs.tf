output "alb_controller_role_arn" {
  description = "IRSA role ARN for AWS Load Balancer Controller."
  value       = try(aws_iam_role.alb_controller[0].arn, null)
}

output "alb_controller_service_account_annotation" {
  description = "Annotation to add to the aws-load-balancer-controller service account."
  value       = try("eks.amazonaws.com/role-arn: ${aws_iam_role.alb_controller[0].arn}", null)
}

