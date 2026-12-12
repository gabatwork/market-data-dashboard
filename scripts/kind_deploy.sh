#!/usr/bin/env bash
# Deploy to this project's kind cluster, creating it if needed, then run the smoke test.
#
#   scripts/kind_deploy.sh       build the image and deploy the local overlay
#   scripts/kind_deploy.sh ci    deploy the ci overlay, using an image that is already built
set -euo pipefail
# shellcheck source=scripts/kind_env.sh
source "$(dirname "$0")/kind_env.sh"

overlay=${1:-local}
image=market-data-dashboard:dev
case $overlay in
  local) docker build --tag "$image" . ;;
  ci) ;;
  *) echo "Unknown overlay: $overlay. Use local or ci." >&2; exit 2 ;;
esac

if [[ $'\n'"$(kind get clusters 2>/dev/null)"$'\n' == *$'\n'"$CLUSTER"$'\n'* ]]; then
  kind export kubeconfig --name "$CLUSTER"
else
  kind create cluster --config deploy/kind.yaml --wait 120s
fi
kind load docker-image "$image" --name "$CLUSTER"

explain_failure() {
  echo "--- Deployment failed. Pods, events and logs:" >&2
  kubectl -n market-data get pods -o wide >&2 || true
  kubectl -n market-data get events --sort-by=.lastTimestamp >&2 || true
  kubectl -n market-data logs deployment/dashboard --all-pods --tail=50 >&2 || true
}
trap explain_failure ERR

existing=$(kubectl -n market-data get deployment dashboard --ignore-not-found -o name)
kubectl apply -k "deploy/overlays/$overlay"
if [[ -n $existing ]]; then
  # The tag is always "dev", so Kubernetes cannot see that the image behind it has changed.
  kubectl -n market-data rollout restart deployment/dashboard
fi
kubectl -n market-data rollout status deployment/dashboard --timeout=120s

# Old pods keep answering for a few seconds, and could pass the smoke test for a broken new version.
wanted=$(kubectl -n market-data get deployment dashboard -o jsonpath='{.spec.replicas}')
for _ in {1..60}; do
  running=$(kubectl -n market-data get pods -o name | wc -l)
  [[ $running -eq $wanted ]] && break
  sleep 1
done
[[ $running -eq $wanted ]]

python3 scripts/smoke_test.py http://127.0.0.1:8070
