# Architecture decisions

Current decisions and trade-offs; revisit when workload requirements change.

- [EKS and reusable Terraform](001-eks-and-terraform.md)
- [Reviewed GitOps with Argo CD](002-reviewed-gitops.md)
- [Optional RDS and separated secrets](003-rds-and-secrets.md)
- [Defer Redis until needed](004-no-redis-yet.md)
- [Prometheus/Grafana and staged Alloy migration](005-metrics-and-logs.md)
- [ALB/ACM with explicit DNS ownership](006-alb-acm-dns.md)
- [Security-driven application maintenance upgrade](007-security-driven-runtime-update.md)
- [Bounded outbound HTTPS exception](008-bounded-https-egress.md)
