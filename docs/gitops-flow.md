# GitOps Flow

Argo CD is the deployment authority for Kubernetes.

## How It Works

1. CI builds and pushes an image to ECR.
2. CI updates the environment values file in Git.
3. Argo CD detects the Git change.
4. Argo CD renders `helm/platform-app` with the environment-specific values.
5. Argo CD syncs the target namespace.

## Application Manifests

- `gitops/argocd/app-dev.yaml`
- `gitops/argocd/app-staging.yaml`
- `gitops/argocd/app-prod.yaml`

Each app uses Argo CD multi-source value files so environment values can live outside the Helm chart.

## Rollback

Rollback is a Git operation:

```bash
git revert <promotion-commit-sha>
git push origin main
```

Argo CD reconciles the previous image tag after the revert.

## Flux

Flux is intentionally documented but not included as an active deployment path. Argo CD is the primary GitOps tool to keep this project focused.

