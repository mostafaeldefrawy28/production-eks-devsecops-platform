variable "cluster_name" {
  description = "EKS cluster name."
  type        = string
}

variable "cluster_version" {
  description = "Kubernetes version for EKS."
  type        = string
}

variable "vpc_id" {
  description = "VPC ID."
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for EKS nodes."
  type        = list(string)
}

variable "cluster_endpoint_public_access" {
  description = "Expose EKS API endpoint publicly."
  type        = bool
  default     = true
}

variable "node_instance_types" {
  description = "Managed node group instance types."
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_min_size" {
  description = "Minimum node count."
  type        = number
}

variable "node_desired_size" {
  description = "Desired node count."
  type        = number
}

variable "node_max_size" {
  description = "Maximum node count."
  type        = number
}

variable "tags" {
  description = "Common resource tags."
  type        = map(string)
  default     = {}
}


variable "cluster_endpoint_public_access_cidrs" {
  description = "Explicit operator CIDRs for optional public API access."
  type        = list(string)
  default     = []
  validation {
    condition     = !var.cluster_endpoint_public_access || length(var.cluster_endpoint_public_access_cidrs) > 0
    error_message = "Public EKS access requires explicit approved CIDRs."
  }
}

variable "database_subnet_cidrs" {
  description = "Private CIDRs used for optional PostgreSQL connectivity."
  type        = list(string)
}
