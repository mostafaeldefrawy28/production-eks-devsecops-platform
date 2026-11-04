terraform {
  required_version = ">= 1.10.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}
provider "aws" { region = var.aws_region }
variable "aws_region" { type = string }
variable "zone_id" { type = string }
variable "hostname" { type = string }
variable "alb_dns_name" {
  description = "Set after Argo creates the ALB; leave null for certificate-only bootstrap."
  type        = string
  default     = null
}
variable "alb_zone_id" {
  description = "CanonicalHostedZoneId of that ALB, not the Route 53 zone."
  type        = string
  default     = null
}
module "dns" {
  source   = "../../modules/dns"
  hostname = var.hostname
  zone_id  = var.zone_id
}
resource "aws_route53_record" "application" {
  count   = var.alb_dns_name == null ? 0 : 1
  zone_id = var.zone_id
  name    = var.hostname
  type    = "A"
  alias {
    name                   = var.alb_dns_name
    zone_id                = var.alb_zone_id
    evaluate_target_health = true
  }
  lifecycle {
    precondition {
      condition     = var.alb_zone_id != null
      error_message = "Set the canonical ALB hosted-zone ID together with its DNS name."
    }
  }
}
output "certificate_arn" { value = module.dns.certificate_arn }
