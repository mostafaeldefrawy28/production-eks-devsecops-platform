output "host" { value = aws_db_instance.this.address }
output "application_secret_arn" { value = aws_secretsmanager_secret.application.arn }
output "master_secret_arn" { value = aws_db_instance.this.master_user_secret[0].secret_arn }
output "secrets_role_arn" { value = aws_iam_role.secrets.arn }
