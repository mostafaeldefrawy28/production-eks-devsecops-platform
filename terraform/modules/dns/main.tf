# Optional module: existing Route 53 public zone, certificate in the ALB region.
variable "zone_id" { type = string }
variable "hostname" { type = string }
variable "tags" {
  type    = map(string)
  default = {}
}
resource "aws_acm_certificate" "this" {
  domain_name       = var.hostname
  validation_method = "DNS"
  tags              = var.tags
  lifecycle { create_before_destroy = true }
}
resource "aws_route53_record" "validation" {
  for_each = { for item in aws_acm_certificate.this.domain_validation_options : item.domain_name => item }
  zone_id  = var.zone_id
  name     = each.value.resource_record_name
  type     = each.value.resource_record_type
  records  = [each.value.resource_record_value]
  ttl      = 60
}
resource "aws_acm_certificate_validation" "this" {
  certificate_arn         = aws_acm_certificate.this.arn
  validation_record_fqdns = [for item in aws_route53_record.validation : item.fqdn]
}
output "certificate_arn" { value = aws_acm_certificate_validation.this.certificate_arn }
