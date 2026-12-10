# Talos

This directory holds the Talos machine configuration for six nodes: control
planes `k8s01`–`k8s03` and workers `k8s04`–`k8s06`. Flux does not apply these
files. Rendering, applying configuration and upgrading node images are separate
operator actions.

## Layout

| Path                                    | Purpose                                                  |
| --------------------------------------- | -------------------------------------------------------- |
| `cluster.yaml.j2`                       | Shared documents for every node                          |
| `controlplane.yaml.j2`                  | Control-plane documents and `machine.type: controlplane` |
| `workers.yaml.j2`                       | Worker documents and `machine.type: worker`              |
| `nodes/controlplane/`, `nodes/workers/` | Per-node patches; directory selects the role             |
| `schematic.yaml.j2`                     | Shared Image Factory extensions and kernel arguments     |
| `schematics/<node>.yaml.j2`             | Optional complete per-node schematic override            |
| `mise.toml`                             | The new rendering, validation and lifecycle tasks        |

## Prerequisites

The root Mise configuration registers `//talos:` tasks and supplies `template`,
`log` and inherited node completion. Review/trust it and install its pinned tools.
Use `mise tasks ls --all` to list the monorepo tasks and
`mise -C talos tasks validate` to validate their definitions. Machine-config
validation is still required before an apply, upgrade, reset or shutdown.

Use the repository's `talosconfig` and `kubeconfig`, selected by
[the root Mise configuration](../.mise/config.toml). The current Kubernetes API
endpoint is `https://k8s.in.homeops.ca:6443`; align the copied `k8s.internal`
references in any external clients, DNS and the API Service annotation before a
rebuild. The shared template, client-generation task, SANs and issuer use this
canonical endpoint.

The pinned installer, running nodes and local `talosctl` must support the
document kinds used here. A template that renders successfully is not
necessarily a valid machine configuration. Validate every role; do not apply
unsupported documents just because they came from the reference repository.
Talos 1.14 keeps etcd CA/member settings under `cluster.etcd`; the newer
`EtcdCAConfig` and `EtcdMemberConfig` types are not supported by the pinned client.
All nodes receive the accepted Kubernetes CA, while only control planes receive
its issuing key and the etcd CA key.

## Secrets and rendering

`talos:secrets` reads the native YAML bundle from Azure Key Vault
`keyvault-kube/talos-secrets`. This is not the legacy flat JSON secret `talos`.
Preserve the original cluster identity when importing that bundle. Neither
1Password nor generating replacement credentials is part of this migration.
The legacy object's fourteen properties map directly to native `cluster`,
`secrets`, `trustdinfo` and `certs` fields. Verify every value after import,
including the original Talos CA, and retain the legacy object during transition.

`render-config` separately reads `network-ups-tools.UPSMON_PASSWORD` and merges
it into `nut.password` for the shared template. It leaves the native identity
bundle unchanged. The task then renders and merges:

```text
cluster.yaml.j2 + role.yaml.j2 + nodes/<role>/<node>.yaml.j2
```

The schematic ID and node name are non-secret Jinja defines. Credentials are
supplied through the rendering input, not password-valued command arguments.
The node directory selects the role patch, which sets `machine.type`.

Rendered configurations contain private keys and credentials. Template errors
can also expose nearby values. Keep output out of commits, public logs and chat;
use private files or direct pipelines when comparing configurations.
`bootstrap:gen-secrets` deliberately replaces cluster identity and is not a
way to recover a missing original bundle. See
[bootstrap secret prerequisites](../bootstrap/README.md#azure-secrets) and the
[rebuild runbook](../docs/REBUILD-RUNBOOK.md).

## Schematics

`schematic-id` posts the rendered extension/kernel-argument list to the Talos
Image Factory. The content-derived ID is used by the installer, image download
and upgrade tasks. A per-node override replaces the entire shared schematic;
it is not a partial patch.

Changing the schematic file does not install extensions on running nodes.
Likewise, enabling an extension is not proof that its service has been configured
or commissioned. In particular, native NUT shutdown requires a reviewed UPS
policy and an attended recovery test, not just a successful image upgrade.

## Validation and application

Run offline validation without contacting the cluster:

```sh
mise run //talos:validate
```

This uses generated, disposable validation credentials and a dummy NUT password;
it does not replace Key Vault secrets or apply configuration. It validates every
node's layered configuration, including both roles.

For a live-cluster refactor, additionally render with the original credentials
and inspect a private before/after comparison. Preview each node separately:

```sh
mise run //talos:render-config k8s01 |
    talosctl -n k8s01 apply-config --file /dev/stdin --dry-run
```

A structural-only change should report no effective change. Intentional changes
need their own rollout, rollback and health checks; a dry run is not an apply or
a reboot authorization.

The retained `just talos` entrypoints forward to Mise, so both interfaces use the
same rendering and native confirmation prompts. Updating these files in Git
does not apply the draft network, logging, runtime-extension or NUT settings.

| Task                                         | Effect                                                         |
| -------------------------------------------- | -------------------------------------------------------------- |
| `render-config <node>`                       | Print the sensitive rendered configuration                     |
| `validate`                                   | Offline schema validation with disposable credentials          |
| `gen-talosconfig`                            | Replace the local client configuration using the stored bundle |
| `download-image <version> [node]`            | Download a schematic-specific installer ISO                    |
| `apply-node <node>`                          | Apply rendered machine configuration after confirmation        |
| `upgrade-node <node>`                        | Upgrade/reboot the node using its schematic                    |
| `upgrade-k8s <version>`                      | Upgrade the cluster's Kubernetes components                    |
| `reboot-node`, `shutdown-node`, `reset-node` | Disruptive operations with confirmation                        |

Apply and upgrade one controlled step at a time. Verify all control-plane/etcd
members, node readiness, storage and workloads afterward. Never use reset,
insecure bootstrap or regenerated secrets to force an already-configured node
through a template migration.
