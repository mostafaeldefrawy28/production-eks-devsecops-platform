terraform {
  required_version = ">= 1.10.0"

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
    tags = { Project = var.project_name, Environment = var.environment, ManagedBy = "terraform" }
  }
}

module "platform" {
  source                               = "../../modules/platform"
  aws_region                           = var.aws_region
  project_name                         = var.project_name
  environment                          = var.environment
  cluster_version                      = var.cluster_version
  vpc_cidr                             = var.vpc_cidr
  private_subnets                      = var.private_subnets
  public_subnets                       = var.public_subnets
  enable_nat_gateway                   = var.enable_nat_gateway
  single_nat_gateway                   = var.single_nat_gateway
  cluster_endpoint_public_access       = var.cluster_endpoint_public_access
  cluster_endpoint_public_access_cidrs = var.cluster_endpoint_public_access_cidrs
  node_instance_types                  = var.node_instance_types
  node_min_size                        = var.node_min_size
  node_desired_size                    = var.node_desired_size
  node_max_size                        = var.node_max_size
  enable_alb_controller_irsa           = var.enable_alb_controller_irsa
  ebs_csi_addon_version                = var.ebs_csi_addon_version
  enable_database                      = var.enable_database
  database_instance_class              = var.database_instance_class
  database_multi_az                    = var.database_multi_az
  database_deletion_protection         = var.database_deletion_protection
  database_final_snapshot_suffix       = var.database_final_snapshot_suffix
}

moved {
  from = module.vpc
  to   = module.platform.module.vpc
}

moved {
  from = module.eks
  to   = module.platform.module.eks
}

moved {
  from = module.iam
  to   = module.platform.module.iam
}

moved {
  from = module.ebs_csi
  to   = module.platform.module.ebs_csi
}
