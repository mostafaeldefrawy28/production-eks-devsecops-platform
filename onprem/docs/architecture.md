# Phase 1 Architecture Decisions

## VirtualBox

1. Why: supplies the local hypervisor for six isolated Ubuntu machines.
2. Problem solved: turns one workstation into a repeatable multi-node failure lab.
3. Dependencies: host virtualization support, RAM, disk, and Vagrant.
4. Failure effect: one stopped VM removes that node; VirtualBox failure removes the whole lab.
5. Detection: `vagrant status`, VirtualBox UI, and failed Ansible SSH.
6. Recovery: start the affected VM or recreate it from Vagrant after preserving any later-phase data requirements.

## Vagrant

1. Why: defines VM identity, resources, hostnames, and networking as code.
2. Problem solved: prevents six manually configured, drifting machines.
3. Dependencies: VirtualBox and the Ubuntu base box.
4. Failure effect: existing VMs may keep running, but lifecycle automation is unavailable.
5. Detection: `vagrant validate` or lifecycle command failure.
6. Recovery: fix the host tool/box issue and rerun the idempotent command.

## Ansible

1. Why: applies the same operating-system baseline to every node.
2. Problem solved: removes manual differences in packages, time, swap, host resolution, and kernel settings.
3. Dependencies: SSH, Python on the guest, inventory, and Vagrant's lab key.
4. Failure effect: VMs exist but may not satisfy Kubernetes prerequisites.
5. Detection: failed play recap, ping failure, or `99-validate.yml` assertion.
6. Recovery: repair connectivity or the failed task, then rerun the playbook.

## Static Private Network

1. Why: gives every future Kubernetes component a stable node address.
2. Problem solved: control-plane, etcd, storage, and observability cannot depend on changing DHCP addresses.
3. Dependencies: an unused `192.168.57.0/24` host-only network.
4. Failure effect: SSH and node-to-node communication fail or reach the wrong network.
5. Detection: Ansible ping, address assertions, host resolution, and route inspection.
6. Recovery: remove the conflict or deliberately change the subnet in all Phase 1 sources before provisioning.

## Reserved API VIP

`192.168.57.10` is documented and included in host resolution but is not assigned during Phase 1. Phase 2 automation assigns it through Keepalived and exposes the Kubernetes API through HAProxy on port `6443`. The co-located kube-apiserver backends listen on port `6444` to prevent a local socket collision.
