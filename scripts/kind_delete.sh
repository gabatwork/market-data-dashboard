#!/usr/bin/env bash
# Delete this project's kind cluster, and no other.
set -euo pipefail
# shellcheck source=scripts/kind_env.sh
source "$(dirname "$0")/kind_env.sh"
kind delete cluster --name "$CLUSTER"
