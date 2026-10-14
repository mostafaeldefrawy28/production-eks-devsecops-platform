# P0 monitoring NetworkPolicy model

The monitoring namespace is isolated by a default-deny policy. Additive,
workload-specific policies then permit the data paths required by the rendered
Helm workloads. A connection is treated as valid only when both the source's
egress and the destination's ingress allow it whenever those endpoints are
isolated.

## Allowed application paths

| Source | Destination | Port | Purpose |
| --- | --- | ---: | --- |
| Prometheus | platform application | TCP/8080 | application metrics |
| Prometheus | kube-state-metrics | TCP/8080 | Kubernetes object metrics |
| Prometheus | node-exporter | TCP/9100 | node metrics |
| Prometheus | Promtail | TCP/3101 | log-agent metrics |
| Prometheus | Loki | TCP/3100 | Loki metrics |
| Prometheus | Alertmanager | TCP/9093 | alert delivery/API |
| Grafana | Prometheus | TCP/9090 | metrics datasource |
| Grafana | Loki | TCP/3100 | logs datasource |
| Grafana | Alertmanager | TCP/9093 | alerting datasource |
| Promtail | Loki | TCP/3100 | log ingestion |
| Alertmanager | Alertmanager | TCP+UDP/9094 | HA gossip |
| ingress-nginx | Grafana | TCP/3000 | intended UI ingress contract |

DNS to CoreDNS and HTTPS on TCP/443 are common egress allowances because chart
controllers, discovery sidecars, notification integrations, and hook jobs need
them. TCP/443 currently uses `0.0.0.0/0`; runtime deployment must replace that
with approved Kubernetes service/VPC destinations where the chosen CNI supports
the required matching behavior.

## Static verification

Run:

```bash
python3 scripts/validate-network-policies.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_p0_validators.py
```

The validator models Kubernetes policy union semantics for the repository's
pod/namespace selectors. It checks the required paths in both directions and
also verifies negative cases such as Promtail-to-Prometheus and an unrelated
monitoring pod-to-Loki remain denied.
The mutation tests deliberately remove Grafana egress, Prometheus ingress, and
the namespace default-deny policy in memory. Each change must flip the expected
connection result; no project manifest is modified.

This is not packet-level evidence. Runtime validation must confirm:

- EKS VPC CNI treatment of `hostNetwork`/node-exporter traffic;
- the actual operator-generated Prometheus and Alertmanager pod labels;
- CoreDNS, kube-proxy, kubelet, and control-plane endpoint labels/CIDRs;
- the deployed ingress implementation (the current policy contract assumes an
  `ingress-nginx` namespace and `app.kubernetes.io/name=ingress-nginx` pods);
- successful queries, log pushes, alert delivery, gossip, and blocked negative
  probes from temporary test pods.

