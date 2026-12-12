# Release to production through Argo CD

Production would be deployed by Argo CD rather than by the pipeline running `kubectl apply`. Argo CD
runs inside the cluster and keeps it matching a branch in Git, so the pipeline never needs access to
the cluster, every release is a commit that can be reviewed or reverted, and changes made by hand are
undone. The release itself is still a mock, as decided in
[ADR 0003](0003-real-kind-deploy-mocked-production.md), because there is no production cluster.

## How a release would work

1. Someone approves the release on GitHub.
2. The pipeline commits the new image digest to a `production` branch, on top of that version of
   `main`.
3. Argo CD sees the commit and applies it. [Its configuration](../../deploy/argocd/application.yaml) is
   in this repo.

## Considered options

- **Committing the digest to `main`:** rejected. Each release would start the pipeline again, and the
  pipeline would need to bypass review on `main`.
- **A separate repository for manifests:** common in larger teams, but more to follow than one app
  needs.
- **Running Argo CD in the kind cluster in CI:** possible, but it would pull from GitHub rather than
  use the change being tested. `scripts/kind_deploy.sh` tests the manifests directly.

## Consequences

- A real release would need permission to push to the `production` branch, and nothing else.
- The pipeline prints the change it would commit and the manifests Argo CD would apply.
