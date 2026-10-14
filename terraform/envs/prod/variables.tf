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
  default     = "prod"
}

variable "cluster_version" {
  description = "EKS Kubernetes version. Verify supported versions in your AWS region before apply."
  type        = string
  default     = "1.33"
}

variable "vpc_cidr" {
  description = "VPC CIDR."
  type        = string
  default     = "10.30.0.0/16"
}

variable "private_subnets" {
  description = "Private subnet CIDRs."
  type        = list(string)
  default     = ["10.30.10.0/24", "10.30.20.0/24", "10.30.30.0/24"]
}

variable "public_subnets" {
  description = "Public subnet CIDRs."
  type        = list(string)
  default     = ["10.30.110.0/24", "10.30.120.0/24", "10.30.130.0/24"]
}

variable "enable_nat_gateway" {
  description = "Enable NAT gateway."
  type        = bool
  default     = true
}

variable "single_nat_gateway" {
  description = "Use one NAT gateway. Set false for one NAT per AZ in stricter production setups."
  type        = bool
  default     = false
}

variable "cluster_endpoint_public_access" {
  description = "Expose EKS API endpoint publicly. Consider private access plus VPN/bastion for production."
  type        = bool
  default     = true
}

variable "node_instance_types" {
  description = "EKS node instance types for the documented production HA profile."
  type        = list(string)
  default     = ["m6i.xlarge"]
}

variable "node_min_size" {
  description = "Minimum node count."
  type        = number
  default     = 3
}

variable "node_desired_size" {
  description = "Desired node count."
  type        = number
  default     = 3
}

variable "node_max_size" {
  description = "Maximum node count."
  type        = number
  default     = 6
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
