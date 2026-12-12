#!/usr/bin/env bash
# Show what a production release would do: scripts/mock_production_deploy.sh sha256:...
#
# Finding the image, changing the manifests and building them are real. Nothing is pushed and there is
# no cluster, so every line about Git or Argo CD starts with MOCK.
set -euo pipefail
cd "$(dirname "$0")/.."

digest=$1
[[ $digest =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "Not an image digest: $digest" >&2; exit 2; }
image=ghcr.io/gabatwork/market-data-dashboard@$digest

docker buildx imagetools inspect "$image" > /dev/null
echo "Found $image"

# Work on a copy. A digest always means the same image, whereas a tag can be moved.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R deploy "$work/deploy"
overlay=deploy/overlays/prod/kustomization.yaml
sed "s|newTag: set-by-pipeline.*|digest: $digest|" "$overlay" > "$work/$overlay"
manifests=$(kubectl kustomize "$work/deploy/overlays/prod")
if [[ $manifests != *"image: $image"* ]]; then
  echo "The production manifests do not use the new image" >&2
  exit 1
fi

quote() { sed 's/^/| /'; }
mock() { while IFS= read -r line; do echo "MOCK: $line"; done; }

mock << STEPS
1. would commit this change to the "production" branch, on top of this version of main:
$(diff -u --label "a/$overlay" --label "b/$overlay" "$overlay" "$work/$overlay" | quote)
2. Argo CD, which watches that branch, would see the change and apply these manifests:
$(quote <<< "$manifests")
3. would wait until Argo CD reports that commit as synced and healthy
4. would test it: python3 scripts/smoke_test.py https://dashboard.example.com
If 3 or 4 failed, would revert the commit, and Argo CD would return to the previous image
STEPS
