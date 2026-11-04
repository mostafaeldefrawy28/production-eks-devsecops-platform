output "cluster_name" {
  value = module.platform.cluster_name
}
output "cluster_endpoint" {
  value = module.platform.cluster_endpoint
}
output "alb_controller_role_arn" {
  value = module.platform.alb_controller_role_arn
}
output "ebs_csi_role_arn" {
  value = module.platform.ebs_csi_role_arn
}
output "kubectl_update_command" {
  value = module.platform.kubectl_update_command
}
output "database" {
  value = module.platform.database
}
output "private_subnet_cidrs" {
  value = module.platform.private_subnet_cidrs
}
output "public_subnet_cidrs" {
  value = module.platform.public_subnet_cidrs
}
