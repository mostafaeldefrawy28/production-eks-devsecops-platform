# Phase 1 Screenshot Evidence

Capture real execution, not rendered configuration.

## 1. Six VMs Running

Command:

```bash
cd onprem
vagrant status
```

Screenshot must show `cp1`, `cp2`, `cp3`, `worker1`, `worker2`, and `worker3` in the running state with the VirtualBox provider.

## 2. Inventory Topology

Command:

```bash
cd onprem/ansible
ansible-inventory --graph
```

Screenshot must show three members under `control_plane`, three under `workers`, and all six under `kubernetes_nodes`.

## 3. Ansible Connectivity

Command:

```bash
ansible kubernetes_nodes -m ping
```

Screenshot must show six successful `pong` results and no unreachable node.

## 4. Hostname and IP Map

Command:

```bash
ansible kubernetes_nodes -a 'hostname; hostname -I'
```

Capture all expected names and `192.168.57.x` addresses.

## 5. Baseline Validation

Command:

```bash
ansible-playbook playbooks/99-validate.yml
```

Capture the final recap with all six nodes successful and zero failures/unreachable results.

Store the resulting evidence under `screenshots/onprem/phase1/` with numbered filenames.

## Phase 2 — Runtime and API HA

1. `ansible kubernetes_nodes -a 'systemctl is-active containerd'` showing six active runtimes.
2. Pinned versions from `kubeadm version`, `kubelet --version`, and `kubectl version --client`.
3. `kubectl get nodes -o wide` showing three control planes and three workers registered. Capture the later all-Ready view after Cilium in Phase 3.
4. `/readyz?verbose` through the VIP.
5. `ip -4 address show dev eth1` showing exactly one owner of `192.168.57.10`.
6. HAProxy and Keepalived active on all three control planes.
7. Before/after output from the opt-in VIP failure test, including measured migration time and successful API readiness.

Store the resulting evidence under `screenshots/onprem/phase2/` with numbered filenames. Use real terminal output; static checks are not live evidence.
