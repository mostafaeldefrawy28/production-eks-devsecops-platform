# Instructions for Codex — Mostafa DevOps EU Workspace

## Mission
Help Mostafa ElDefrawy prove existing Cloud & DevOps capabilities, prepare strong portfolio projects, and pursue European funded-startup engineering opportunities. Candidate is in Egypt and is open to Egypt-based remote work or employer-supported relocation.

## Scope and ground rules
- Read `README.md`, `docs/CODEX_FIRST_TASK.md`, and `docs/EVIDENCE_CHECKLIST.md` before changing project material.
- Start with an inventory and an explicit plan. Distinguish original files, candidate statements, independently validated evidence, assumptions, and new demo code.
- Never invent repositories, test output, project architecture, performance metrics, dates, testimonials, client names, or company hiring status.
- Original EKS, LaravelOps, and Ansible source are not included. `portfolio/` currently contains **intake notes**, not functioning implementations.
- Do not infer a production deployment from a lab implementation; distinguish the two.
- Do not expose `private/`, personal contact details, recruiter correspondence, client material, or any proprietary code in a public repository.
- Never read or reveal secrets in `.env`, Terraform state, kubeconfig, Azure/AWS credentials, CI tokens, or similar files. Propose redaction and gitignore hygiene before sharing code.
- Never execute any resource-creating or destructive cloud operation (Terraform apply/destroy, kubectl apply/delete, aws/az changes), contact employers, send emails, or publish commits without explicit user approval.
- Before a change, explain expected result and how it will be verified. Prefer small diffs, tests, and clear runbooks.
- For startup research, always revalidate funding announcements, active jobs, location restrictions, visa support, and source dates. Do not equate 'Remote Europe' with 'remote from Egypt'.
- Resume outcomes such as **1–2 days → <2h** and **8+ applications monitored** are CV-reported until supporting evidence is supplied.

## Project goals / stack
- AWS, Azure, Terraform, Ansible, Linux, Docker, Kubernetes, EKS, AKS
- GitLab CI/CD, GitHub Actions, Jenkins, Helm, Argo CD (GitOps)
- Prometheus, Grafana, Alertmanager, ELK; Trivy, SonarQube, security controls
- Target roles: Junior/Mid DevOps Engineer, Cloud Engineer, Platform Engineer, relevant SRE / AI Infrastructure roles

## First action when real source is added
1. Inventory files, stacks, licensing, dependencies, sensitive data; never print secrets.
2. Explain what is actually implemented vs claims in the CV.
3. Propose a minimal, locally testable validation plan. Avoid cloud costs unless approved.
4. Prepare architecture, quickstart, CI/CD explanation, security review, screenshots checklist, and honest README.
5. After verification, draft a company-specific one-page value proposition using demonstrable evidence.

## Output style
Use precise, concise English for public technical README files and outreach. Arabic is fine for planning and user guidance. Keep externally published claims accurate and defensible.
