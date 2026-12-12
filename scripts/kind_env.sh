# shellcheck shell=bash disable=SC2034 # The scripts that source this use CLUSTER.
# Shared by the kind scripts. Credentials stay in this project, so kubectl here can only reach this
# project's cluster, whatever else this machine is set up to use.
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit
export KUBECONFIG="$PWD/.kube/config"
CLUSTER=market-data
