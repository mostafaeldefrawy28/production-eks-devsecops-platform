# Superseded

النسخة دي كانت للـstatic/build-progress carousel فقط. النسخة النهائية التي تجمع Phase 1 وPhase 2 مع Live Evidence موجودة هنا:

`../linkedin-phases1-2/POST_AR.md`

لا تستخدم `linkedin-onprem-part1-carousel.pdf` للنشر بعد اكتمال الدليل الحي.

<!--
# LinkedIn Post — On-Prem HA Platform Part 1

## Upload

Upload `linkedin-onprem-part1-carousel.pdf` as a LinkedIn document. Suggested document title:

```text
From DevOps Platform to Platform Engineering + SRE
```

The PDF already contains the seven slides in the correct order. The individual PNG files are available for a normal image carousel.

## Caption

إن الـKubernetes Cluster يكون شغال... دي مش نهاية القصة.

السؤال الأهم:

What happens when things fail?

بدأت أوسّع مشروع Production EKS DevSecOps Platform بإضافة Track جديد ومستقل:

```text
EKS Platform        -> Managed Kubernetes on AWS
On-Prem HA Platform -> Self-Managed Kubernetes
```

الهدف مش مجرد تشغيل Kubernetes محليًا، لكن بناء Platform نقدر نختبر عليها:

Build -> Deploy -> Observe -> Break -> Detect -> Failover -> Recover -> Restore

في المرحلة الحالية أضفت:

- Six-node architecture: 3 Control Planes + 3 Workers.
- Vagrant وAnsible automation منفصلة عن AWS/EKS.
- Resource-aware lab profile بإجمالي 9 GiB guest RAM.
- containerd مع SystemdCgroup وruntime validation.
- Kubernetes 1.36.3 مع central version pinning.
- Kubernetes API VIP ثابت على 192.168.57.10:6443.
- HAProxy وKeepalived على الـControl Planes.
- kubeadm automation للـbootstrap وcontrol-plane/worker joins.
- Validation playbooks وpreflight checks وexplicit rollback controls.
- Controlled VIP failure test يقيس failover time ويعيد الخدمة تلقائيًا.

أهمية الإضافة دي إن المشروع بدأ ينتقل من DevOps tools integration إلى تفكير أقرب لـPlatform Engineering + SRE:

- Availability بدل مجرد installation.
- Repeatable automation بدل manual configuration.
- Failure domains واضحة.
- Recovery procedures قابلة للتنفيذ.
- Version pinning وsafe upgrades.
- Evidence وقياسات بدل افتراض إن HA تعمل.

الـautomation والـstatic validation نجحوا. الخطوة التالية هي تشغيل الـlab فعليًا وتوثيق:

- Six running VMs.
- Kubernetes nodes and API readiness.
- VIP owner and measured failover.
- Cilium/Hubble networking.
- Worker and control-plane failures.
- GitOps self-healing.
- Observability during incidents.
- Backup and restore.

High Availability مش معناها إن أي عدد من الـNodes يقع وكل شيء يفضل شغال.

معناها إنك تحدد failure scope، تصمم له، تختبره، وتقيس نتيجة التعافي.

Fail -> Detect -> Observe -> Recover -> Measure -> Document

#Kubernetes #PlatformEngineering #SRE #DevOps #Ansible #HighAvailability #InfrastructureAsCode

## Accuracy Note

This is a Part 1 / build-progress post. Do not replace `STATIC EVIDENCE` with live claims until `vagrant status`, `kubectl get nodes`, and the VIP failover test have actually passed.
-->
