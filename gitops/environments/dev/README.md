# Dev GitOps Values

Argo CD reads this file as the environment-specific Helm override for the `platform-dev` namespace. The CI pipeline updates only the `image.repository` and `image.tag` fields during promotion.

