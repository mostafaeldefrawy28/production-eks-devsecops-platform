variable "name" {
  type = string
}
variable "environment" {
  type = string
}
variable "vpc_id" {
  type = string
}
variable "subnet_ids" {
  type = list(string)
}
variable "node_security_group_id" {
  type = string
}
variable "instance_class" {
  type = string
}
variable "multi_az" {
  type = bool
}
variable "oidc_provider_arn" {
  type = string
}
variable "oidc_provider" {
  type = string
}
variable "tags" {
  type = map(string)
}
variable "final_snapshot_suffix" {
  description = "Change before teardown to prevent snapshot identifier collisions."
  type        = string
  default     = "retained"
}
variable "deletion_protection" {
  type    = bool
  default = true
}
