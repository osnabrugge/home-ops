set default-list
set default-script
set positional-arguments
set quiet
set script-interpreter := ['bash', '-euo', 'pipefail']
set shell := ['bash', '-euo', 'pipefail', '-c']

[doc('Apply Talos config to a node through Mise')]
apply-node node *args:
    mise run //talos:apply-node "$@"

[doc('Download Talos machine image')]
download-image version node="":
    mise run //talos:download-image "$@"

[doc('Reboot a node')]
reboot-node node:
    mise run //talos:reboot-node "$@"

[doc('Render Talos config for a node')]
render-config node:
    mise run //talos:render-config "$@"

[doc('Reset a node')]
reset-node node *args:
    mise run //talos:reset-node "$@"

[doc('Shutdown a node')]
shutdown-node node *args:
    mise run //talos:shutdown-node "$@"

[doc('Upgrade Kubernetes version on the cluster')]
upgrade-k8s version:
    mise run //talos:upgrade-k8s "$@"

[doc('Upgrade Talos version on a node')]
upgrade-node node *args:
    mise run //talos:upgrade-node "$@"

[private]
schematic-file node="":
    file="{{ source_directory() }}/schematics/${1:-}.yaml.j2"
    [[ -f "$file" ]] || file="{{ source_directory() }}/schematic.yaml.j2"
    printf '%s\n' "$file"

[private]
schematic-id node="":
    mise run //talos:schematic-id "$@"

[private]
machine-image node="":
    mise run //talos:render-config "$@" | yq -r -e 'select(.kind == "UnattendedInstallConfig") | .installer.image'
