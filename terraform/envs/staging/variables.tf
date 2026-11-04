variable "aws_region" {
  description = "AWS region."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name used in resource names."
  type        = string
  default     = "platform"
}

variable "environment" {
  description = "Environment name."
  type        = string
  default     = "staging"
}

variable "cluster_version" {
  description = "Explicit EKS version; choose supported versions and upgrade existing clusters one minor at a time."
  type        = string
}

variable "vpc_cidr" {
  description = "VPC CIDR."
  type        = string
  default     = "10.20.0.0/16"
}

variable "private_subnets" {
  description = "Private subnet CIDRs."
  type        = list(string)
  default     = ["10.20.10.0/24", "10.20.20.0/24", "10.20.30.0/24"]
}

variable "public_subnets" {
  description = "Public subnet CIDRs."
  type        = list(string)
  default     = ["10.20.110.0/24", "10.20.120.0/24", "10.20.130.0/24"]
}

variable "enable_nat_gateway" {
  description = "Enable NAT gateway."
  type        = bool
  default     = true
}

variable "single_nat_gateway" {
  description = "Use one NAT gateway in staging to control cost."
  type        = bool
  default     = true
}

variable "cluster_endpoint_public_access" {
  description = "Expose EKS API endpoint publicly."
  type        = bool
  default     = false
}

variable "node_instance_types" {
  description = "EKS node instance types for the documented staging profile."
  type        = list(string)
  default     = ["t3.large"]
}

variable "node_min_size" {
  description = "Minimum node count."
  type        = number
  default     = 2
}

variable "node_desired_size" {
  description = "Desired node count."
  type        = number
  default     = 2
}

variable "node_max_size" {
  description = "Maximum node count."
  type        = number
  default     = 4
}

variable "enable_alb_controller_irsa" {
  description = "Create IAM role for AWS Load Balancer Controller."
  type        = bool
  default     = true
}

variable "ebs_csi_addon_version" {
  description = "EBS CSI managed add-on version verified as compatible with this cluster. Null uses the EKS default."
  type        = string
  default     = null
  nullable    = true
}

variable "cluster_endpoint_public_access_cidrs" {
  description = "Approved operator/VPN CIDRs. Required when the public API is enabled."
  type        = list(string)
  default     = []
  validation {
    condition     = alltrue([for cidr in var.cluster_endpoint_public_access_cidrs : can(cidrnetmask(cidr)) && cidr != "0.0.0.0/0"])
    error_message = "Use explicit IPv4 operator CIDRs, never 0.0.0.0/0."
  }
}
variable "enable_database" {
  description = "Opt in to billable RDS and application-secret IRSA."
  type        = bool
  default     = false
}
variable "database_instance_class" {
  description = "RDS instance class; size after measuring the workload."
  type        = string
  default     = "db.t4g.micro"
}
variable "database_multi_az" {
  description = "RDS standby across AZs; enable for production after cost review."
  type        = bool
  default     = false
}

variable "database_deletion_protection" {
  description = "Keep true except during an approved teardown with retained backups."
  type        = bool
  default     = true
}
variable "database_final_snapshot_suffix" {
  description = "Unique final snapshot suffix; change before an approved teardown."
  type        = string
  default     = "retained"
}
