terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.tags
  }
}

locals {
  tags = {
    Project     = var.project_name
    Environment = "shared"
    ManagedBy   = "terraform"
    Repository  = "production-eks-devsecops-platform"
  }
}

module "ecr" {
  source = "../../modules/ecr"

  name                          = var.repository_name
  image_tag_mutability          = var.image_tag_mutability
  scan_on_push                  = var.scan_on_push
  untagged_image_retention_days = var.untagged_image_retention_days
  tags                          = local.tags
}
