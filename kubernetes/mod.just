set default-list
set default-script
set positional-arguments
set quiet
set script-interpreter := ['bash', '-euo', 'pipefail']
set shell := ['bash', '-euo', 'pipefail', '-c']

[doc('Apply local Flux Kustomization through Mise')]
apply-ks ns ks:
    mise run //kubernetes:apply-ks "$@"

[doc('Browse a PVC')]
browse-pvc ns claim:
    mise run //kubernetes:browse-pvc "$@"

[doc('Debug a node')]
debug-node node:
    mise run //kubernetes:debug-node "$@"

[doc('Delete local Flux Kustomization')]
delete-ks ns ks:
    mise run //kubernetes:delete-ks "$@"

[doc('Prune pods in Failed, Pending, or Succeeded state')]
prune-pods:
    mise run //kubernetes:prune-pods

[doc('List emergency_ro RBD mounts; fix=1 deletes owning Pods only after healthy Ceph checks')]
rbd-ro fix='0':
    mise run //kubernetes:rbd-ro "$@"

[doc('Quick cluster health sweep focused on workloads and recent warnings')]
health-sweep:
    mise run //kubernetes:health-sweep

[doc('Mute infra alerts for a planned maintenance window (auto-expires)')]
maintenance-start hours='2':
    mise run //kubernetes:maintenance-start "$@"

[doc('Expire active maintenance-window silences')]
maintenance-stop:
    mise run //kubernetes:maintenance-stop

[doc('Show active maintenance-window silences')]
maintenance-status:
    mise run //kubernetes:maintenance-status

[arg('resource', pattern='hr|ks|gitrepo|ocirepo|es')]
[doc('Sync a resource')]
sync resource:
    mise run //kubernetes:sync "$@"

[doc('View secret metadata without decoding values')]
view-secret ns secret:
    mise run //kubernetes:view-secret --metadata-only "$@"

[doc('Copy the Flux sops-age key into a namespace')]
seed-sops-key ns:
    mise run //kubernetes:seed-sops-key "$@"

[doc('Copy kopiur-repository-secret into a namespace')]
seed-kopiur-secret ns:
    mise run //kubernetes:seed-kopiur-secret "$@"

[private]
render-local-ks ns ks:
    mise run //kubernetes:render-local-ks "$@"
