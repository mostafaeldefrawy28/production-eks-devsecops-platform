# P0 capacity model

This is a static scheduling model, not AWS runtime evidence. It renders the pinned
Helm charts, totals Kubernetes CPU/memory requests for the monitoring stack and
the application's minimum HPA replica count, and reserves 20% of raw instance
capacity for Kubernetes system components, rollout surge, and estimation error.
Actual EKS `Node Allocatable`, topology, EBS attachment, and CNI behavior must be
checked in a runtime environment before the platform can be called production-ready.

## Selected profiles

| Environment | Intended use | Nodes | Instance assumption | Raw capacity | 80% planning budget |
| --- | --- | ---: | --- | --- | --- |
| dev | Low-cost, non-HA development | 1 | `t3.large` (2 vCPU, 8 GiB) | 2 vCPU, 8 GiB | 1.6 vCPU, 6.4 GiB |
| staging | Two-node integration | 2 | `t3.large` (2 vCPU, 8 GiB) | 4 vCPU, 16 GiB | 3.2 vCPU, 12.8 GiB |
| prod | Prometheus/Alertmanager HA | 3 | `m6i.xlarge` (4 vCPU, 16 GiB) | 12 vCPU, 48 GiB | 9.6 vCPU, 38.4 GiB |

The production choice replaces the previous three `t3.large` nodes. That prior
shape supplied only 6 raw vCPU while the old monitoring requests alone totalled
6.20 vCPU. The selected profile avoids CPU burst credits for the production
baseline and preserves one node for each of the three Prometheus and Alertmanager
replicas required by their hard pod anti-affinity.

Grafana remains a single replica because its current embedded database and
`ReadWriteOnce` PVC do not constitute a safe HA design. Loki is also single-binary
and single-replica. Therefore “production HA” in this model applies only to the
Prometheus and Alertmanager components, not the entire observability stack.

## Reproducible result

Run from the repository root:

```bash
python3 scripts/validate-capacity.py
```

Validated rendered totals on 2026-10-14:

| Environment | Total requests | Total limits | Result against planning budget |
| --- | --- | --- | --- |
| dev | 1.075 vCPU, 2.42 GiB | 4.60 vCPU, 5.47 GiB | PASS |
| staging | 2.250 vCPU, 6.11 GiB | 9.30 vCPU, 13.24 GiB | PASS |
| prod | 5.600 vCPU, 10.21 GiB | 15.80 vCPU, 22.58 GiB | PASS |

The production monitoring portion is 4.85 requested vCPU / 8.72 GiB and 12.80
limited vCPU / 19.58 GiB. It is below the namespace quota of 10 requested vCPU /
16 GiB and 24 limited vCPU / 36 GiB. Limits may exceed node capacity because they
are not scheduling reservations; requests and runtime usage still require
observation under load.

## Runtime checks still required

- Compare this model with `kubectl describe node` allocatable values and actual
  system pod requests on the selected EKS AMI.
- Confirm all replicas schedule across three Availability Zones and that required
  anti-affinity is satisfied during a node drain.
- Exercise a rolling deployment with HPA at minimum and peak replicas.
- Check EBS CSI volume provisioning/attachment and Grafana/Loki recovery.
- Measure CPU, memory, storage, and burst behavior with representative load, then
  revise requests from evidence.

