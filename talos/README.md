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
Talos 1.15 supports `EtcdCAConfig` and `EtcdMemberConfig` on control planes.
The legacy `cluster.etcd` settings are deprecated but remain supported and
cannot be combined with the new documents. This upgrade does not migrate etcd
configuration or rotate any CA.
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

## Talos 1.15 rollout

[Talos 1.15](https://github.com/siderolabs/talos/releases/tag/v1.15.0) changes
boot/system disk detection. CRI and kubelet now wait for PCR 11 to lock, even
without a TPM: `STATE`, `EPHEMERAL`, and TPM-keyed volumes must be ready, and
`STATE` key slots must be in sync. The installer model selector does not verify
these runtime volumes.

1. Suspend `etcd-defrag` first. The [Tuppr plan](../kubernetes/apps/system-upgrade/tuppr/upgrades/talosupgrade.yaml)
   starts suspended, so the canary cannot run regardless of which manifest
   Flux reconciles first. Confirm both manifests have reconciled and Tuppr
   reports the upgrade as suspended. Wait for any pending or running defrag
   Job to finish. Both checks below must return `true`; do not run defrag
   manually while its schedule is suspended.

    ```sh
    kubectl -n kube-system get cronjob etcd-defrag -o json |
      jq -e '.spec.suspend == true and ((.status.active // []) | length == 0)'
    kubectl -n kube-system get jobs -o json |
      jq -e 'all(
        .items[] | select(any(.metadata.ownerReferences[]?;
          .kind == "CronJob" and .name == "etcd-defrag"));
        any(.status.conditions[]?;
          .status == "True" and (.type == "Complete" or .type == "Failed"))
      )'
    ```

2. Before enabling the canary, record `talosctl get systemdisk` and
   `talosctl get volumestatus` on each node. Confirm system volumes are ready,
   etcd and Ceph are healthy, and a current etcd backup is available. Check
   image filesystem usage and registry reachability. Verify that the
   `kubernetes.io/hostname=k8s01` selector matches only `node/k8s01`. After
   these checks and the defrag checks pass, approve a separate Git change
   removing only `tuppr.home-operations.com/suspend` from the TalosUpgrade.
   This enables only `k8s01` and keeps Tuppr's health, drain, and
   volume-detach checks.

    Tuppr 0.5.16 can retain the previous campaign's `Completed` state when
    the target changes while suspended. Check the actual node version and
    the target of the recorded pre-pulls. If no upgrade job or reboot is
    active and the same canary and etcd guards still hold, clear the stale
    progress with the controller's one-shot reset:

    ```sh
    kubectl annotate talosupgrade/talos \
      tuppr.home-operations.com/reset="$(date -u +%FT%TZ)"
    ```

    Tuppr consumes the annotation. Do not put it in Git.

3. After reboot, require a PCR 11 lock resource from
   `talosctl -n k8s01 get pcrlockstatus 11` and a running CRI from
   `talosctl -n k8s01 service cri`. Compare `bootdisk`, `systemdisk` and
   `volumestatus` against the baseline, confirm the node is Ready on v1.15.0,
   and verify etcd, Ceph and workload recovery. If any check fails, stop
   without widening the selector.
4. This rollout adopts the new default image GC thresholds, **75% high / 65%
   low** instead of 85% / 80%, unless explicitly overridden on a node. Image GC
   can run immediately above 75% usage; it frees unused images before the
   default `DiskPressure` threshold. On the canary, confirm the effective
   thresholds through the kubelet `configz` endpoint, check for `DiskPressure`
   or image-pull failures, and verify workloads can pull images and restart.
5. Only after the canary passes, approve a separate Git change removing the
   selector to roll the remaining nodes. Keep `etcd-defrag` suspended across
   the mixed-version window; resume it through Git once all control planes
   run v1.15.0 and etcd is healthy. Do not bundle a Kubernetes version bump
   into any rollout stage.
