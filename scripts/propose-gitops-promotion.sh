#!/usr/bin/env bash
set -euo pipefail
: "${GH_TOKEN:?Missing GitHub token}"
: "${GITHUB_SHA:?Missing release commit}"
: "${GITHUB_RUN_ID:?Missing run ID}"
: "${GITHUB_RUN_ATTEMPT:?Missing run attempt}"
: "${GITHUB_REPOSITORY:?Missing repository}"
: "${IMAGE_REPOSITORY:?Missing image repository}"
: "${IMAGE_TAG:?Missing scanned image tag}"
case "${TARGET_ENV:-}" in staging|prod) ;; *) echo 'Invalid TARGET_ENV' >&2; exit 1 ;; esac
# The cloud job has no cluster access. Its only Git write is a fresh review branch.
git fetch origin main
git merge-base --is-ancestor "$GITHUB_SHA" origin/main
promotion_branch="gitops/${TARGET_ENV}-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
git switch -c "$promotion_branch" origin/main
python3 scripts/update-gitops-image.py "$TARGET_ENV" "$IMAGE_REPOSITORY" "$IMAGE_TAG"
git config user.name 'platform-release[bot]'
git config user.email 'platform-release@users.noreply.github.com'
git add "gitops/environments/$TARGET_ENV/app-values.yaml"
git diff --cached --quiet && { echo 'No promotion change' >&2; exit 1; }
git commit -m "chore(gitops): propose $TARGET_ENV image $IMAGE_TAG"
gh auth setup-git
git push origin "HEAD:refs/heads/$promotion_branch"
body_file=$(mktemp)
trap 'rm -f "$body_file"' EXIT
cat > "$body_file" <<BODY
Publish the scanned image from commit $GITHUB_SHA to $TARGET_ENV.

Image: $IMAGE_REPOSITORY:$IMAGE_TAG

Review the diff and CI evidence before merging. Argo CD reconciles after merge.
This PR does not change infrastructure, ingress, secrets or database schema.
BODY
gh pr create --repo "$GITHUB_REPOSITORY" --base main --head "$promotion_branch" \
  --draft --title "Promote $TARGET_ENV to $IMAGE_TAG" --body-file "$body_file"
