# Mostafa ElDefrawy — DevOps Portfolio & EU Startup Outreach

**Private VS Code / Codex workspace** — prepared 14 October 2026.

> **Archived intake snapshot:** This nested workspace does not contain a copied EKS source tree under `portfolio/aws-eks-devsecops/source/`. The parent `production-eks-devsecops-platform` repository **does** contain the actual Terraform, application, Helm, GitOps, monitoring and CI source at its root. For current evidence, use the parent [case study](../portfolio-case-study.md) and [evidence matrix](../evidence-matrix.md); do not treat the intake instructions below as the current project status.

This workspace organizes two related but distinct tracks:

1. **Technical proof of work:** audit, document, and—only when original code is available—improve cloud/DevOps projects for a public portfolio.
2. **European startup outreach:** match funded startups to verified opportunities, propose specific value, and track personalized contact.

## Important: current status

- The original **AWS EKS DevSecOps source code is NOT included in this nested intake workspace**. The parent repository now contains the implementation; the historical statement here does not describe the parent repository. Do not infer AWS runtime from source presence.
- CV achievements (e.g. provisioning reduced from 1–2 days to under 2 hours) are **candidate-reported**, not independently verified.
- Outreach templates are drafts. **No message has been sent.**
- Startup hiring / funding details are snapshots and must be rechecked before sending.
- The `private/` directory contains identifying documents and company outreach records. It is ignored by Git and must NOT be put in a public portfolio repository.

## Quick start — Windows + VS Code + Codex

1. Extract the ZIP to e.g. `C:\Users\<you>\Documents\Mostafa-DevOps-EU-Workspace`.
2. In VS Code: File > Open Folder > select **Mostafa-DevOps-EU-Workspace**, or open `Mostafa-DevOps-EU.code-workspace`.
3. From VS Code Extensions, install **Codex – OpenAI's coding agent** (publisher: OpenAI) using the official Marketplace link in `docs/SETUP_VSCODE_CODEX.md`.
4. Open Codex Sidebar, sign in with your ChatGPT account.
5. Open `docs/CODEX_FIRST_TASK.md` and paste the first prompt into Codex.
6. Place your original EKS project inside `portfolio/aws-eks-devsecops/source/` **only after checking no secrets/client-protected code are included**. This folder starts empty.
7. Do not run Terraform `apply`, Kubernetes deployments, or any cloud-changing command without explicit approval and cost/safety review.

## Workspace layout

```text
Mostafa-DevOps-EU-Workspace/
├── AGENTS.md                             # Ground rules for Codex
├── docs/
│   ├── SETUP_VSCODE_CODEX.md            # Official setup instructions
│   ├── CODEX_FIRST_TASK.md              # Copy/paste starting prompt
│   ├── EVIDENCE_CHECKLIST.md            # How to substantiate claims
│   └── OUTREACH_WORKFLOW.md             # 30-day approach
├── portfolio/
│   ├── aws-eks-devsecops/README.md      # Project intake; source not present
│   ├── laravelops/README.md             # Project intake; source not present
│   └── ansible-linux/README.md          # Project intake; source not present
├── private/                             # CVs, spreadsheets, case study, drafts
├── .vscode/                              # Editor setup
└── Mostafa-DevOps-EU.code-workspace
```

## Current priority

**First technical action:** inspect the actual AWS EKS project source, identify reproducible evidence, then write a publishable README and architecture diagram. Without source, do not claim a working demo exists.

**First outreach action:** after preparing proof-of-work, re-verify Expanse / Clastix / sci2sci hiring rules and Egypt-remote / relocation eligibility before sending.

No scheduled recurring monitoring is active as part of this workspace.
