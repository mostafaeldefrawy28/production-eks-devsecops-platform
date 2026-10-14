output "addon_name" {
  description = "EKS managed add-on name."
  value       = aws_eks_addon.this.addon_name
}

output "role_arn" {
  description = "IRSA role ARN used by the EBS CSI controller."
  value       = aws_iam_role.this.arn
}
