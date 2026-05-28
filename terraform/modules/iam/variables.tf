variable "cluster_name" {
  description = "EKS cluster name."
  type        = string
}

variable "oidc_provider_arn" {
  description = "OIDC provider ARN from EKS."
  type        = string
}

variable "oidc_provider_url" {
  description = "OIDC issuer URL or host/path from EKS."
  type        = string
}

variable "enable_alb_controller_irsa" {
  description = "Create IRSA role for AWS Load Balancer Controller."
  type        = bool
  default     = true
}

variable "tags" {
  description = "Common resource tags."
  type        = map(string)
  default     = {}
}

