#!/usr/bin/env bash
# Delete this project's kind cluster, and no other.
set -euo pipefail
source "$(dirname "$0")/kind_env.sh"
kind delete cluster --name "$CLUSTER"
