#!/usr/bin/env bash
# Show what a production deploy would do: scripts/mock_production_deploy.sh sha256:...
#
# Finding the image and building the manifests are real. Nothing is applied, because there is no
# production cluster, so every line about one starts with MOCK.
set -euo pipefail
cd "$(dirname "$0")/.."

digest=$1
[[ $digest =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "Not an image digest: $digest" >&2; exit 2; }
repository=ghcr.io/gabatwork/market-data-dashboard
image=$repository@$digest

docker buildx imagetools inspect "$image" > /dev/null
echo "Found $image"

# A digest always means the same image, whereas a tag can be moved.
manifests=$(kubectl kustomize deploy/overlays/prod)
manifests=${manifests//"$repository:set-by-pipeline"/"$image"}
if [[ $manifests != *"image: $image"* || $manifests == *set-by-pipeline* ]]; then
  echo "The production manifests do not use the new image" >&2
  exit 1
fi

echo "MOCK: would run: kubectl apply -f - with these manifests:"
while IFS= read -r line; do
  echo "MOCK: | $line"
done <<< "$manifests"
echo "MOCK: would run: kubectl -n market-data rollout status deployment/dashboard --timeout=120s"
echo "MOCK: would run: python3 scripts/smoke_test.py https://dashboard.example.com"
echo "MOCK: if either failed, would run: kubectl -n market-data rollout undo deployment/dashboard"
