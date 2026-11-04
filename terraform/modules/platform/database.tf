module "database" {
  source                 = "../rds"
  count                  = var.enable_database ? 1 : 0
  name                   = local.name
  environment            = var.environment
  vpc_id                 = module.vpc.vpc_id
  subnet_ids             = module.vpc.private_subnets
  node_security_group_id = module.eks.node_security_group_id
  instance_class         = var.database_instance_class
  multi_az               = var.database_multi_az
  oidc_provider_arn      = module.eks.oidc_provider_arn
  oidc_provider          = module.eks.oidc_provider
  deletion_protection    = var.database_deletion_protection
  final_snapshot_suffix  = var.database_final_snapshot_suffix
  tags                   = local.tags
}
