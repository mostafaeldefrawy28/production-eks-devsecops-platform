# Phase 6 — P0 static validation gate

Validated locally on 2026-10-14 with Terraform 1.15.3. The four root modules
used separate temporary `TF_DATA_DIR` directories. Existing module sources
were copied into those directories and `-get=false` prevented module downloads.
The five lockfile-selected HashiCorp providers were downloaded once from the
official registry into a shared temporary plugin cache and reused by subsequent
roots. AWS credential environment variables were removed from the Terraform
process; metadata credentials were disabled.

For each root, the commands were equivalent to:

```bash
TF_DATA_DIR=<isolated temporary directory> \
TF_PLUGIN_CACHE_DIR=<shared temporary cache> \
terraform -chdir=<root> init -backend=false -input=false -lockfile=readonly -get=false -no-color

TF_DATA_DIR=<same isolated directory> \
TF_PLUGIN_CACHE_DIR=<same shared cache> \
terraform -chdir=<root> validate -no-color
```

| Root module | `init` exit | `validate` exit | Validation result |
| --- | ---: | ---: | --- |
| `terraform/envs/dev` | 0 | 0 | Configuration is valid |
| `terraform/envs/staging` | 0 | 0 | Configuration is valid |
| `terraform/envs/prod` | 0 | 0 | Configuration is valid |
| `terraform/shared/ecr` | 0 | 0 | Configuration is valid |

Provider versions: `aws 5.100.0`, `cloudinit 2.4.0`, `null 3.3.0`, `time 0.14.0`,
and `tls 4.3.0`. Terraform reported the downloaded packages as signed by
HashiCorp. The three environment lockfiles had SHA-256
`13369958b520a623bfe848febf35b5af3a825cb4cbb44d9361edff16f49d0bd1`
before and after; the shared ECR lockfile had SHA-256
`4c666089f19251c562fa001bab814535a963b8b27f2cafe0f5a91506e99afdd8`
before and after.

The NetworkPolicy and Capacity validators also passed. Four mutation tests
confirmed that blocking a required connection, removing default-deny, or
inflating Prometheus CPU requests changes the expected result to failure.

The P0 static gate is closed. This is not runtime evidence: EKS scheduling,
NetworkPolicy enforcement by the selected CNI, storage provisioning, node-loss
behavior, and ECR state ownership remain separate checks. No Terraform plan,
apply, import, state operation, cloud deployment, image push, commit, or Git push
was performed.

