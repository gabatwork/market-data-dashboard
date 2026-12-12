#!/usr/bin/env bash
# Check the Dockerfile, shell scripts, workflows and Kubernetes manifests. Needs only Docker and
# kubectl. Dependabot does not read these versions, so update tag and digest together by hand.
set -euo pipefail
cd "$(dirname "$0")/.."

hadolint=hadolint/hadolint:v2.16.1@sha256:e34c5043282e5d76212d5aff8e0cf002fb9348d6ccf19bd487b4a4675a16ff6d
shellcheck=koalaman/shellcheck:v0.12.0@sha256:58f379f5dc85dd049c9795f66706745f7cf9c8638f5149f4a5b87c0d42de4149
actionlint=rhysd/actionlint:1.7.12@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667
kubeconform=ghcr.io/yannh/kubeconform:v0.8.0@sha256:faffaf43f95aa6425306e1ab8d6fcad72acb9049158f38e574c085ea1ec0f64e

run() { docker run --rm --interactive --volume "$PWD:/repo:ro" --workdir /repo "$@"; }

echo "== Dockerfile"
run --network none "$hadolint" hadolint Dockerfile

echo "== Shell scripts"
run --network none "$shellcheck" --external-sources scripts/*.sh .githooks/pre-commit

echo "== Workflows"
run --network none "$actionlint" -color

echo "== Kubernetes manifests"
for overlay in local ci prod; do
  echo "$overlay:"
  # Downloads the official schemas, then rejects unknown fields as well as wrong ones.
  kubectl kustomize "deploy/overlays/$overlay" |
    run "$kubeconform" -strict -summary -kubernetes-version 1.37.0
done

echo "Argo CD application:"
# Argo CD's types are not part of Kubernetes, so their schema comes from a public catalogue.
catalogue=https://raw.githubusercontent.com/datreeio/CRDs-catalog/d2e317b7e8745be8edec578f8fab731be1a4a345
run "$kubeconform" -strict -summary \
  -schema-location "$catalogue/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json" \
  deploy/argocd/application.yaml
