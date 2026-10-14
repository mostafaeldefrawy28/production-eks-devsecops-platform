# Phase 2 Runbook — Runtime and HA Kubernetes Bootstrap

## Scope

Phase 2 installs containerd and Kubernetes `1.36.3`, holds the Kubernetes Debian packages, configures the API VIP, bootstraps three stacked-etcd control planes, and joins three workers. Cilium is deliberately deferred to Phase 3, so registered nodes may remain `NotReady` in this phase.

## Resource Budget

The default constrained `demo` profile runs six VMs with 6.375 GiB total assigned guest RAM:

- three control planes: 1536 MiB and 1 vCPU each;
- three workers: 640 MiB and 1 vCPU each;
- minimum Windows host capacity checked for this evidence lab: 15 GiB RAM and 18 GiB free disk.

This profile is deliberately below kubeadm's general 2 GiB/2 vCPU control-plane recommendation and requires the documented `NumCPU,Mem` preflight exceptions. It exists only for the constrained evidence run; use the `lite` profile (9 GiB total guest RAM) for normal bootstrap/CNI work.

Do not lower control planes below 2 GiB or 2 vCPU. The 20 GiB disk guardrail covers the base lab, bootstrap, and CNI only; free additional space before registry, storage, backup, or observability phases.

## API Port Design

Clients and kubeadm always use `192.168.57.10:6443`. HAProxy and kube-apiserver share each control-plane VM, so they cannot both bind the same address/port socket:

```text
kubectl/kubeadm
      |
192.168.57.10:6443  (Keepalived VIP + HAProxy)
      |
      +-- cp1 192.168.57.11:6444
      +-- cp2 192.168.57.12:6444
      +-- cp3 192.168.57.13:6444
```

`net.ipv4.ip_nonlocal_bind=1` allows HAProxy to stay configured on standby nodes before they own the VIP. Keepalived uses unicast VRRP and withdraws ownership if its local HAProxy process fails.

## Provision

Phase 1 live validation must pass first.

```bash
cd onprem
LAB_PROFILE=lite ./scripts/provision-phase2.sh
```

The script runs each idempotent playbook in order. Join tokens expire after 30 minutes and are hidden with Ansible `no_log`; no token or certificate key is committed.

## Validate

```bash
cd onprem
./scripts/validate-phase2.sh

cd ansible
ansible cp1 -b -a 'kubectl --kubeconfig /etc/kubernetes/admin.conf get nodes -o wide'
ansible cp1 -b -a 'kubectl --kubeconfig /etc/kubernetes/admin.conf get --raw=/readyz?verbose'
ansible control_plane -a 'ip -4 address show dev enp0s8'
ansible control_plane -b -a 'systemctl is-active haproxy'
ansible control_plane -b -a 'systemctl is-active keepalived'
```

Exactly one control plane must own `192.168.57.10`. The API readiness check must pass, and all six names must be registered. `NotReady` is expected until Phase 3 installs Cilium.

## Controlled VIP Failure

Run only after normal validation succeeds:

```bash
cd onprem
CONFIRM_FAILOVER_TEST=onprem-vip ./failure-tests/04-vip-owner-failure.sh
```

The test detects the owner, stops only Keepalived there, waits up to 30 seconds for a different owner, validates `/readyz` through the VIP, reports elapsed time, and restores Keepalived using a trap.

## Rollback

Reset Kubernetes state while retaining the VMs and installed packages:

```bash
cd onprem
CONFIRM_RESET=onprem-phase2 ./scripts/reset-phase2.sh
```

Destroying the six VMs remains a separate Phase 1 cleanup action:

```bash
CONFIRM_DESTROY=onprem-phase1 ./scripts/cleanup.sh
```

Neither command touches AWS/EKS, Docker data, or repository files.

## Success Criteria

- containerd is active with `SystemdCgroup = true` on all nodes;
- kubeadm, kubelet, and kubectl match the central pin and are held;
- HAProxy and Keepalived are active on all control planes;
- exactly one control plane owns the VIP;
- `/readyz?verbose` succeeds through the VIP;
- three control planes and three workers are registered;
- the opt-in Keepalived failure test moves the VIP and retains API access.
