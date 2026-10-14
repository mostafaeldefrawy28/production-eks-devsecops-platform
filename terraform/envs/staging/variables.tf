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
  description = "EKS Kubernetes version. Verify supported versions in your AWS region before apply."
  type        = string
  default     = "1.33"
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
  default     = true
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
