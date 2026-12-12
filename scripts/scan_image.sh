#!/usr/bin/env bash
# Scan a saved image for known vulnerabilities: scripts/scan_image.sh image.tar
#
# Fails on high or critical ones that have a fix. Those without one are listed but cannot be acted on.
# Dependabot does not read this version, so update tag and digest together by hand. Pinning matters
# here: Trivy's own releases were briefly compromised in March 2026.
set -euo pipefail

trivy=ghcr.io/aquasecurity/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
archive=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")

scan() {
  docker run --rm --volume "$archive:/image.tar:ro" --volume market-data-trivy:/root/.cache \
    "$trivy" image --input /image.tar --scanners vuln --severity HIGH,CRITICAL --no-progress \
    --table-mode detailed "$@"
}
scan --exit-code 0
scan --exit-code 1 --ignore-unfixed --quiet
