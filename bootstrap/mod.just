set default-list
set default-script
set positional-arguments
set quiet
set script-interpreter := ['bash', '-euo', 'pipefail']
set shell := ['bash', '-euo', 'pipefail', '-c']

[doc('Bootstrap a Talos & Kubernetes cluster through Mise')]
cluster:
    mise run //bootstrap:cluster

[private]
nodes:
    mise run //bootstrap:nodes

[private]
k8s:
    mise run //bootstrap:k8s

[private]
kubeconfig lb="cilium":
    if [[ "$1" == "cilium" ]]; then
        mise run //bootstrap:kubeconfig
    else
        mise run //bootstrap:kubeconfig --direct
    fi

[private]
base:
    mise run //bootstrap:base

[private]
apps:
    mise run //bootstrap:apps

[private]
api-ready:
    mise run //bootstrap:api-ready

[private]
nodes-ready:
    mise run //bootstrap:nodes-ready
