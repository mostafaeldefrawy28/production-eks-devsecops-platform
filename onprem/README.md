# On-Premises HA Kubernetes Platform

This directory is the self-managed Kubernetes track that coexists with the existing AWS EKS implementation.

Phase 1 creates the virtual infrastructure and operating-system baseline. Phase 2 adds containerd, pinned Kubernetes packages, a co-located HAProxy/Keepalived API endpoint, and kubeadm bootstrap automation. Cilium and all platform add-ons remain outside Phase 2.

## Phase Status

- Phase 0: EKS baseline frozen and documented.
- Phase 1: automation implemented; live VM creation requires a prepared VirtualBox/Vagrant/Ansible host.
- Phase 2: automation implemented and statically validated; live execution requires Phase 1 VMs.
- Phase 3 and later: not started.

## Phase 1 Architecture

```mermaid
flowchart TB
  host[Operator Host] --> vagrant[Vagrant]
  vagrant --> virtualbox[VirtualBox]
  virtualbox --> cp1[cp1 192.168.57.11]
  virtualbox --> cp2[cp2 192.168.57.12]
  virtualbox --> cp3[cp3 192.168.57.13]
  virtualbox --> worker1[worker1 192.168.57.21]
  virtualbox --> worker2[worker2 192.168.57.22]
  virtualbox --> worker3[worker3 192.168.57.23]
  ansible[Ansible] --> cp1
  ansible --> cp2
  ansible --> cp3
  ansible --> worker1
  ansible --> worker2
  ansible --> worker3
```

The address `192.168.57.10` is reserved now for the later Kubernetes API VIP. Phase 1 does not assign it.

## Resource Profiles

Both profiles create all six nodes.

| Profile | Control planes | Workers | Minimum host RAM | Minimum free disk |
| --- | --- | --- | ---: | ---: |
| `demo` (default) | 3 × 1536 MiB, 1 vCPU | 3 × 640 MiB, 1 vCPU | 15 GiB | 18 GiB |
| `lite` | 3 × 2048 MiB, 2 vCPU | 3 × 1024 MiB, 1 vCPU | 12 GiB | 20 GiB |
| `full` | 3 × 2048 MiB, 2 vCPU | 3 × 2048 MiB, 2 vCPU | 16 GiB | 80 GiB |

`demo` assigns 6.375 GiB total guest RAM so the six-node topology can be demonstrated on this constrained workstation. It is intentionally below kubeadm's general 2 GiB/2 vCPU control-plane recommendation and requires the documented `NumCPU,Mem` preflight exceptions; it is evidence-lab sizing only—not production guidance. Use `lite` or `full` for repeatable extension work. Harbor, Longhorn, and the full observability stack require additional resources and must be introduced and measured separately.

## Host Prerequisites

- x86_64 host with hardware virtualization enabled.
- Vagrant 2.4 or newer.
- VirtualBox 7.
- Ansible Core 2.16 or newer.
- Python 3 with PyYAML.
- At least eight logical CPUs.
- No conflicting route for `192.168.57.0/24`.

The default `bento/ubuntu-24.04` box is configured in [versions.env](versions.env) and can be overridden without changing the Vagrantfile.

### Windows + WSL

VirtualBox runs on Windows, while the `vagrant` command and Ansible run inside WSL. Follow the [official Vagrant WSL guidance](https://developer.hashicorp.com/vagrant/docs/other/wsl):

1. install the same Vagrant version on Windows and inside WSL;
2. install Ansible inside WSL;
3. set `VAGRANT_WSL_ENABLE_WINDOWS_ACCESS=1`;
4. add the Windows VirtualBox installation directory to the WSL `PATH`;
5. verify WSL can reach the VirtualBox host-only subnet before provisioning.

On this WSL2 host, VirtualBox NAT forwarding is bound to the Windows loopback. Use the Windows Vagrant executable so the communicator reaches that endpoint:

```bash
export VAGRANT_BIN="/mnt/c/Program Files/Vagrant/bin/vagrant.exe"
"${VAGRANT_BIN}" status
```

The Vagrantfile disables synced folders, and Windows Vagrant can read this repository through the WSL UNC path, so moving it to `/mnt/c` is not required.

## Validate Without Creating VMs

```bash
cd onprem
./scripts/validate-static.sh
```

## Preflight

```bash
cd onprem
LAB_PROFILE=lite ./scripts/preflight.sh
```

For WSL using the Windows VirtualBox provider:

```bash
export VAGRANT_WSL_ENABLE_WINDOWS_ACCESS=1
export PATH="$PATH:/mnt/c/Program Files/Oracle/VirtualBox"
LAB_PROFILE=lite ./scripts/preflight.sh
```

## Provision Phase 1

```bash
cd onprem
LAB_PROFILE=lite ./scripts/provision-phase1.sh
```

The script performs:

1. host preflight;
2. `vagrant validate`;
3. creation of all six VMs;
4. inventory and SSH preflight;
5. idempotent OS baseline configuration;
6. live baseline assertions.

## Required Manual Validation

```bash
cd onprem
vagrant status

cd ansible
ansible-inventory --graph
ansible kubernetes_nodes -m ping
ansible-playbook playbooks/99-validate.yml
```

All six VMs must report running and every Ansible ping must return `pong`.

## Phase 2 — HA Kubernetes Bootstrap

Phase 2 keeps the client endpoint at `192.168.57.10:6443`. Because HAProxy and kube-apiserver are co-located on each control-plane VM, kube-apiserver listens locally on `6444`; HAProxy owns the VIP socket on `6443` and health-checks the three local API backends.

```bash
cd onprem
LAB_PROFILE=lite ./scripts/provision-phase2.sh
./scripts/validate-phase2.sh
```

The nodes are expected to remain `NotReady` until Cilium is installed in Phase 3. Phase 2 proves API readiness, one-and-only-one VIP owner, three stacked-etcd control planes, three registered workers, containerd health, and package pins.

The reversible VIP test is opt-in:

```bash
cd onprem
CONFIRM_FAILOVER_TEST=onprem-vip ./failure-tests/04-vip-owner-failure.sh
```

See [docs/phase2-ha-kubernetes.md](docs/phase2-ha-kubernetes.md) before running bootstrap or rollback.

## Phase 1 Success Criteria

- Three control-plane VMs and three worker VMs exist.
- Hostnames and static private IPs match [config/lab.yml](config/lab.yml).
- SSH and Ansible connectivity work for all six nodes.
- Every node resolves every other node through `/etc/hosts`.
- Chrony runs, swap is disabled, and required modules/sysctl values are active.
- The baseline playbook is idempotent.
- Kubernetes and containerd packages remain absent.

## Cleanup and Rollback

Destroying the lab requires an explicit confirmation value:

```bash
cd onprem
CONFIRM_DESTROY=onprem-phase1 ./scripts/cleanup.sh
```

This removes only Vagrant machines defined by this directory. It does not touch AWS, EKS, Minikube, Docker data, or repository files.

## Evidence

Use [docs/screenshots.md](docs/screenshots.md) for exact Phase 1 screenshots. Record real output only; static validation is not evidence that VMs ran.

The checks executed in the current environment and their blockers are recorded in [docs/phase1-validation.md](docs/phase1-validation.md).

## Next Phase

Phase 3 installs Cilium and Hubble, then moves all six registered nodes from `NotReady` to `Ready`. Do not begin it until Phase 2 live validation passes.
