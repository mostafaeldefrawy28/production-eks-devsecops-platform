variable "cluster_name" {
  description = "EKS cluster name."
  type        = string
}

variable "oidc_provider_arn" {
  description = "EKS OIDC provider ARN."
  type        = string
}

variable "oidc_provider_url" {
  description = "EKS OIDC issuer URL or host/path."
  type        = string
}

variable "addon_version" {
  description = "Pinned EBS CSI add-on version. Null lets EKS select its default compatible version."
  type        = string
  default     = null
  nullable    = true
}

variable "preserve_on_delete" {
  description = "Preserve the add-on in the cluster when its Terraform resource is destroyed."
  type        = bool
  default     = false
}

variable "tags" {
  description = "Common resource tags."
  type        = map(string)
  default     = {}
}
