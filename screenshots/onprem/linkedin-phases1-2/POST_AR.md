# LinkedIn Post — On-Prem HA Kubernetes | Phases 1 + 2

## Document upload

ارفع الملف `linkedin-onprem-phases1-2-carousel.pdf` كـLinkedIn Document بالعنوان:

```text
On-Prem HA Kubernetes — Phases 1 & 2 | Live Evidence
```

الـPDF يحتوي على 8 Slides بالترتيب الصحيح، والـPNG files متاحة لو هتنشرها كصور منفصلة.

## Caption

إنك تكتب Kubernetes automation حاجة… وإنك تشغلها وتوقع جزء منها وتشوف النتيجة حاجة تانية تمامًا.

بعد مشروع **Production EKS DevSecOps Platform** بدأت Track جديد داخل نفس الـRepository:

```text
EKS Platform        -> Managed Kubernetes on AWS
On-Prem HA Platform -> Self-Managed Kubernetes
```

السؤال في الـTrack الجديد لم يكن:

**هل أقدر أشغل Kubernetes؟**

لكن:

**ماذا يحدث للـPlatform عندما جزء منها يقع؟**

نفذت أول مرحلتين فعليًا، والنتائج الموجودة في الـcarousel ناتجة من الـLab الحقيقية وليست mockups أو static validation فقط.

### Phase 1 — Virtual Infrastructure + OS Baseline

بنيت Lab مكونة من:

- 3 Control Plane Nodes.
- 3 Worker Nodes.
- Private network ثابتة `192.168.57.0/24`.
- Kubernetes API VIP محجوزة على `192.168.57.10:6443`.

استخدمت **Vagrant + VirtualBox + Ansible** لتحويل الـtopology والـIP addresses والـOS preparation إلى Code قابلة لإعادة التشغيل.

الـlive validation أثبت:

- الـ6 VMs بحالة `running`.
- الـ6 Nodes رجعت Ansible `pong`.
- Hostnames والـprivate IPs صحيحة.
- Swap متوقف.
- Chrony يعمل.
- Kernel modules وsysctl values المطلوبة لـKubernetes مطبقة.

### Phase 2 — Runtime + Multi-Control-Plane Kubernetes + API HA

بعدها نفذت:

- containerd مع `SystemdCgroup`.
- Kubernetes `v1.36.3` مع central version pinning وpackage holds.
- kubeadm bootstrap للـcontrol plane الأولى.
- انضمام `cp2` و`cp3` كـstacked-etcd control planes.
- انضمام الـ3 Workers من خلال الـVIP.
- HAProxy على الـ3 control planes.
- Keepalived لاختيار owner واحد للـVIP.

الـAPI path أصبح:

```text
kubectl
   -> 192.168.57.10:6443
   -> Keepalived + HAProxy
   -> cp1 / cp2 / cp3
```

ثم نفذت Failure Test متحكمًا فيه:

```text
Detect current VIP owner
-> Stop Keepalived on that owner
-> Observe VIP migration
-> Validate Kubernetes API
-> Restore Keepalived automatically
```

النتيجة في آخر تشغيل موثق:

```text
VIP moved cp1 -> cp2 in 6s
API remained reachable
HA validation passed
```

النقطة المهمة بالنسبة لي ليست رقم 6 ثوانٍ وحده، لكن إن الـclaim أصبح له Evidence قابلة لإعادة التنفيذ والقياس.

والتشغيل الحي كشف Bugs لم تظهر في الـstatic checks، منها:

- Interface name مختلف عن الافتراض الأول.
- `kubeadm upload-certs` كان يحتاج نفس HA config حتى لا يعمل auto-detect للـNAT address.
- JSON parsing داخل HA validator احتاج تصحيحًا.

وده بالضبط سبب أهمية الاختبار الحقيقي: الـautomation لا تصبح موثوقة لأنها تبدو صحيحة، بل لأنها واجهت النظام الفعلي وتم إصلاح ما ظهر منها.

### ملاحظة مهمة عن الـEvidence

العقد الستة **مسجلة** في Kubernetes، لكنها تظهر حاليًا `NotReady` لأن CNI لم تُثبت بعد. ده متوقع عند نهاية Phase 2، وليس Claim مخفيًا.

Phase 3 ستكون:

- Cilium + Hubble.
- انتقال العقد إلى `Ready`.
- Connectivity tests وNetworkPolicy evidence.

وبعدها:

- MetalLB.
- Persistent Storage.
- GitOps self-healing.
- Observability أثناء الـincidents.
- Worker وcontrol-plane failure tests.
- Backup وDisaster Recovery.

المشروع بدأ ينتقل من تجميع DevOps tools إلى طريقة تفكير أقرب فعلًا لـ**Platform Engineering + SRE**:

- Repeatable infrastructure بدل manual setup.
- Availability بدل مجرد installation.
- Failure domains واضحة.
- Recovery procedures قابلة للتنفيذ.
- Version pinning وsafe change control.
- Measurements وevidence بدل الافتراضات.

الـframework الذي سأكمل به هو:

**Fail -> Detect -> Observe -> Failover -> Recover -> Measure -> Document**

#Kubernetes #PlatformEngineering #SRE #DevOps #Ansible #HighAvailability #InfrastructureAsCode #Kubeadm #VirtualBox

## Screenshot order

1. `01-cover.png` — النتائج الأساسية للمرحلتين.
2. `02-two-phase-architecture.png` — حدود Phase 1 وPhase 2 والـHA path.
3. `03-vagrant-status-live.png` — الست VMs بحالة running.
4. `04-ansible-ping-live.png` — ستة Ansible SUCCESS/pong.
5. `05-phase1-validation-live.png` — BASELINE_OK على الست عقد.
6. `06-runtime-versions-live.png` — containerd active وKubernetes v1.36.3.
7. `07-kubernetes-nodes-live.png` — 3 control planes + 3 workers مسجلين، مع NotReady موضحة.
8. `08-vip-failover-live.png` — VIP cp1 -> cp2 في 6s والـAPI بقي متاحًا.

