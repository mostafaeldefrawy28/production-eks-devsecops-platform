# Provider-mocked plans verify configuration only; no AWS requests/resources.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{}" }
  }
  mock_resource "aws_db_instance" {
    defaults = {
      address = "private-postgres.test"
      master_user_secret = [{
        secret_arn    = "arn:aws:secretsmanager:us-east-1:123456789012:secret:master"
        kms_key_id    = "test-key"
        secret_status = "active"
      }]
    }
  }
}
variables {
  name                   = "platform-test"
  environment            = "prod"
  vpc_id                 = "vpc-0123456789abcdef0"
  subnet_ids             = ["subnet-0123456789abcdef0", "subnet-abcdef01234567890"]
  node_security_group_id = "sg-0123456789abcdef0"
  instance_class         = "db.t4g.micro"
  multi_az               = true
  oidc_provider_arn      = "arn:aws:iam::123456789012:oidc-provider/oidc.eks.us-east-1.amazonaws.com/id/TEST"
  oidc_provider          = "oidc.eks.us-east-1.amazonaws.com/id/TEST"
  tags                   = { Test = "no-aws" }
}
run "private_encrypted_recoverable_database" {
  command = plan
  assert {
    condition     = !aws_db_instance.this.publicly_accessible && aws_db_instance.this.storage_encrypted
    error_message = "RDS must remain private and encrypted."
  }
  assert {
    condition     = aws_db_instance.this.manage_master_user_password && aws_db_instance.this.password == null
    error_message = "Master passwords must be managed outside Terraform values."
  }
  assert {
    condition     = aws_db_instance.this.backup_retention_period == 14 && aws_db_instance.this.deletion_protection && !aws_db_instance.this.skip_final_snapshot
    error_message = "Production backup/deletion safeguards must remain enabled."
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.postgres.from_port == 5432 && aws_vpc_security_group_ingress_rule.postgres.to_port == 5432 && aws_vpc_security_group_ingress_rule.postgres.cidr_ipv4 == null
    error_message = "PostgreSQL ingress must reference the node SG, not a public CIDR."
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.postgres.referenced_security_group_id == var.node_security_group_id
    error_message = "Only configured platform nodes may connect."
  }
  assert {
    condition     = aws_secretsmanager_secret.application.recovery_window_in_days == 30
    error_message = "Keep the application-secret recovery window."
  }
}
