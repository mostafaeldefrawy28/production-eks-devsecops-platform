variable "aws_region" {
  description = "AWS region that owns the shared ECR repository."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name used in resource tags."
  type        = string
  default     = "platform"
}

variable "repository_name" {
  description = "Shared ECR repository name used by all environments."
  type        = string
  default     = "platform-app"
}

variable "image_tag_mutability" {
  description = "ECR tag mutability."
  type        = string
  default     = "IMMUTABLE"

  validation {
    condition     = contains(["IMMUTABLE", "MUTABLE"], var.image_tag_mutability)
    error_message = "image_tag_mutability must be IMMUTABLE or MUTABLE."
  }
}

variable "scan_on_push" {
  description = "Enable ECR basic image scanning on push."
  type        = bool
  default     = true
}

variable "untagged_image_retention_days" {
  description = "Days to retain untagged images."
  type        = number
  default     = 14

  validation {
    condition     = var.untagged_image_retention_days >= 1
    error_message = "untagged_image_retention_days must be at least 1."
  }
}
