terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# The ECR repository now belongs to terraform/shared/ecr. This guard removes
# the legacy address from this state without deleting the remote repository.
removed {
  from = module.ecr

  lifecycle {
    destroy = false
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.tags
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}

locals {
  name         = "${var.project_name}-${var.environment}"
  cluster_name = "${local.name}-eks"
  azs          = slice(data.aws_availability_zones.available.names, 0, 3)

  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    Repository  = "production-eks-devsecops-platform"
  }
}

module "vpc" {
  source = "../../modules/vpc"

  name               = "${local.name}-vpc"
  cluster_name       = local.cluster_name
  cidr               = var.vpc_cidr
  azs                = local.azs
  private_subnets    = var.private_subnets
  public_subnets     = var.public_subnets
  enable_nat_gateway = var.enable_nat_gateway
  single_nat_gateway = var.single_nat_gateway
  tags               = local.tags
}

module "eks" {
  source = "../../modules/eks"

  cluster_name                   = local.cluster_name
  cluster_version                = var.cluster_version
  cluster_endpoint_public_access = var.cluster_endpoint_public_access
  vpc_id                         = module.vpc.vpc_id
  private_subnet_ids             = module.vpc.private_subnets
  node_instance_types            = var.node_instance_types
  node_min_size                  = var.node_min_size
  node_desired_size              = var.node_desired_size
  node_max_size                  = var.node_max_size
  tags                           = local.tags
}

module "iam" {
  source = "../../modules/iam"

  cluster_name               = module.eks.cluster_name
  oidc_provider_arn          = module.eks.oidc_provider_arn
  oidc_provider_url          = module.eks.oidc_provider
  enable_alb_controller_irsa = var.enable_alb_controller_irsa
  tags                       = local.tags
}

module "ebs_csi" {
  source = "../../modules/ebs-csi"

  cluster_name      = module.eks.cluster_name
  oidc_provider_arn = module.eks.oidc_provider_arn
  oidc_provider_url = module.eks.oidc_provider
  addon_version     = var.ebs_csi_addon_version
  tags              = local.tags
}
