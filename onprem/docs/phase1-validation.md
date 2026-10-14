# Phase 1 Validation Report

## Run Metadata

- Date: 2026-08-07
- Environment: WSL2 on Windows
- WSL CPUs: 12
- WSL memory visible: approximately 7.6 GiB
- Windows physical memory: approximately 16 GiB
- Windows C: free space observed by latest preflight: 9 GiB
- Vagrant: 2.4.9 inside WSL
- Matching Windows Vagrant: not installed or not accessible
- VirtualBox: not installed or not accessible
- Ansible: not permanently installed

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| YAML parsing | PASSED | Every Phase 1 YAML file loaded successfully |
| Topology invariants | PASSED | Six expected names/IPs, unique addresses, reserved VIP |
| Inventory consistency | PASSED | Static inventory matches `config/lab.yml` |
| Phase boundary | PASSED | Baseline roles do not install containerd or Kubernetes packages |
| Bash syntax | PASSED | All Phase 1 shell scripts passed `bash -n` |
| Vagrantfile Ruby syntax | PASSED | Embedded Vagrant Ruby returned `Syntax OK` |
| Ansible playbook syntax | PASSED | All three playbooks passed using an ephemeral ansible-core environment |
| Ansible inventory graph | PASSED | Three control planes and three workers rendered under `kubernetes_nodes` |
| Host preflight | BLOCKED | Historical result before host preparation; rerun preflight against the current 20 GiB bootstrap/CNI minimum |
| `vagrant validate` | NOT RUN | VirtualBox provider is unavailable from the current WSL environment |
| `vagrant status` | NOT RUN | No lab VMs were created |
| Six-node Ansible ping | NOT RUN | No lab VMs were created |
| Live OS baseline assertions | NOT RUN | No lab VMs were created |
| Idempotence run | NOT RUN | Requires running lab VMs |

## Commands Executed

```bash
./onprem/scripts/validate-static.sh
LAB_PROFILE=lite ./onprem/scripts/preflight.sh
```

An ephemeral ansible-core virtual environment was also used to execute:

```bash
ansible-playbook --syntax-check playbooks/00-preflight.yml
ansible-playbook --syntax-check playbooks/01-os-baseline.yml
ansible-playbook --syntax-check playbooks/99-validate.yml
ansible-inventory --graph
```

The temporary environment was removed after validation.

## Live Validation Required

Phase 1 cannot be called operationally proven until all of the following pass on a prepared host:

```bash
cd onprem
LAB_PROFILE=lite ./scripts/provision-phase1.sh
./scripts/validate-phase1.sh
```

The expected proof is six running VMs, six Ansible `pong` responses, and a successful `99-validate.yml` recap.
