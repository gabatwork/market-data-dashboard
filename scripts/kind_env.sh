# Shared by the kind scripts. Credentials stay in this project, so kubectl here can only reach this
# project's cluster, whatever else this machine is set up to use.
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export KUBECONFIG="$PWD/.kube/config"
CLUSTER=market-data
