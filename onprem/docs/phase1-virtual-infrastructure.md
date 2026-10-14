# Phase 1 Runbook — Virtual Infrastructure and Ansible

## Scope

Phase 1 creates six Ubuntu 24.04 VMs and configures only the operating-system prerequisites. It does not install Kubernetes or a container runtime.

## Source of Truth

- Topology and profiles: `config/lab.yml`
- Base box and minimum versions: `versions.env`
- VM lifecycle: `Vagrantfile`
- SSH inventory: `ansible/inventory/hosts.ini`
- Baseline: `ansible/playbooks/01-os-baseline.yml`
- Assertions: `ansible/playbooks/99-validate.yml`

## Provision

```bash
cd onprem
./scripts/validate-static.sh
LAB_PROFILE=lite ./scripts/preflight.sh
LAB_PROFILE=lite ./scripts/provision-phase1.sh
```

Rerun the baseline to demonstrate idempotence:

```bash
cd onprem/ansible
ansible-playbook playbooks/01-os-baseline.yml
```

The second recap should report no unexpected changes.

## Validation

```bash
cd onprem
vagrant status

cd ansible
ansible-inventory --graph
ansible kubernetes_nodes -m ping
ansible all -a 'hostname -I'
ansible all -a 'systemctl is-active chrony'
ansible all -a 'swapon --show'
ansible all -a 'sysctl net.ipv4.ip_forward'
ansible-playbook playbooks/99-validate.yml
```

## Safe Failure Checks

Phase 1 does not claim Kubernetes failover. It can safely prove infrastructure detection:

1. halt one VM with `vagrant halt worker3`;
2. confirm its Ansible ping fails while the other five still answer;
3. recover it with `vagrant up worker3`;
4. rerun the ping and validation playbook.

Do not present this as workload failover; no Kubernetes scheduler exists yet.

## Rollback

```bash
cd onprem
CONFIRM_DESTROY=onprem-phase1 ./scripts/cleanup.sh
```

The operation deletes all six lab VMs and their Phase 1 state. It is recoverable by reprovisioning because Phase 1 contains no workload data.

## Troubleshooting

### Host preflight fails

Install the missing host tools or free the required RAM/disk. Do not lower thresholds merely to force six VMs onto an unsafe host.

### SSH key rejected

The lab deliberately sets `config.ssh.insert_key = false` and uses Vagrant's well-known lab key. Confirm the VM came from this Vagrantfile and the inventory points to `~/.vagrant.d/insecure_private_key`. Never reuse this approach outside an isolated lab.

### Host-only subnet conflict

Inspect routes before changing anything:

```bash
ip -4 route show
```

If another network owns `192.168.57.0/24`, choose a new subnet and update the lab config, inventory, group variables, and documentation together.

### One node does not resolve peers

```bash
cd onprem/ansible
ansible <node> -a 'cat /etc/hosts'
ansible <node> -a 'getent hosts cp1 worker3 kubernetes-api'
```

Rerun `01-os-baseline.yml` after correcting the source data.
