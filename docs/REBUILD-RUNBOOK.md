# Talos Control-Plane Rebuild Runbook

> **Scope:** An explicitly approved Talos/Kubernetes rebuild. The full bootstrap
> targets every declared control-plane and worker node, not just three controllers.
> It is not a routine upgrade or a procedure for recovering surviving etcd data.
> **Versions:** follow the [Talos target](../kubernetes/apps/system-upgrade/tuppr/upgrades/talosupgrade.yaml) and [Kubernetes target](../kubernetes/apps/system-upgrade/tuppr/upgrades/kubernetesupgrade.yaml).
> **Identity:** preserve the original native bundle in `keyvault-kube/talos-secrets`.

---

## Quick path (automated)

Start with non-destructive validation:

```sh
mise -C talos tasks validate
mise -C bootstrap tasks validate
mise run //talos:validate
```

Only after the recovery scope, original credentials, backups and rollback have
been verified and the rebuild is approved:

```sh
mise run //bootstrap:cluster
```

The sequence is `nodes -> k8s -> kubeconfig --direct -> base -> apps -> kubeconfig`.
It applies every template under `talos/nodes/*/`, bootstraps the first configured
controller and installs the critical-path platform before handing over to Flux.
Use the [bootstrap guide](../bootstrap/README.md#bootstrap-stages) for the actual
stage contract and the [Talos guide](../talos/README.md) for node operations.
The removed `just talos rebuild/preflight/render/apply/bootstrap/verify` recipes
are not an alternative recovery interface.

---

## Detailed runbook

### Upstream-aligned manifest maintenance

Use the corresponding `onedr0p/home-ops` application and component as the starting
point for changes. Preserve local chart pins, credentials, resource sizing and
storage identities rather than copying upstream environment values.

Single-consumer chart sources use a native HelmRelease OCI template:

```yaml
spec:
    chart:
        kind: OCIRepository
        spec:
            url: oci://registry.example/charts/example
            ref:
                tag: "1.2.3"
```

When folding an existing source into its HelmRelease, retain its digest,
authentication, polling settings and any non-default layer selection. Native OCI
templates already select the Helm chart layer with the `copy` operation; omit
that redundant `layerSelector` block. Removing it must leave the generated
source's effective configuration unchanged, including its polling interval.
Check all consumers before removing the standalone source and its Kustomize
resource entry. The generated source becomes helm-controller-owned; this is a
source ownership transition, not a chart upgrade. Keep shared or bootstrap
sources separate until their ownership and bootstrap dependencies have been
verified.

Compare effective chart/source configuration and rendered resource identities
before applying. Do not mix this cleanup with a Kubernetes upgrade, namespace
move, database migration or controller/PVC conversion. A successful local render
does not prove the generated source reconciles: verify the HelmRelease and its
generated OCIRepository after the eventual rollout.

Application configuration payloads belong under the owning `app/resources/` and
use native `configMapGenerator` entries. Preserve existing ConfigMap names with
`disableNameSuffixHash: true`, data keys, trailing-newline behaviour and Flux
substitution annotations. The explicit payload exclusions in `.oxfmtrc.json`
protect migrated JSON/YAML bytes from accidental formatter-driven rollouts;
they do not exclude the Kustomizations or other manifests from formatting.
Compare complete rendered resources and live ConfigMap data, not just parsed
application settings, before calling a layout-only change equivalent.

An application with an already-populated legacy PVC can retain a Kopiur
`Restore` in `AwaitingPvcDataSourceRef`: it is a dormant populator, not a failed
application restore. Home Assistant's original bound PVC still references its
VolSync destination. Its Kustomization therefore checks the actual HelmRelease
with an explicit health check and leaves `wait` at its default of `false`
instead of waiting for every resource, including that unused populator. Do not
recreate the PVC or remove restore protection to clear this dependency gate.

`kubectl kopiur doctor` 0.11.6 can report these `AwaitingClaim` populators as
overdue despite `Stalled=False`. Check whether a claim actually references the
Restore before diagnosing a stuck mover. Agregarr retains its 5 GiB
OpenEBS cache because that StorageClass cannot grow the existing claim.

The Rook operator overrides the Ceph-CSI image to include the
[RBD `DeleteVolume` retry fix](https://github.com/ceph/ceph-csi/pull/6599).
For an `image ID is empty` warning, correlate the event with the exact PV and
check both active RBD images and trash before intervening. A PV and image that
are already gone do not need manual cleanup. After a CSI change, verify a
scheduled Kopiur backup succeeds and its temporary claim and PV are removed.

### Prerequisites

Use the [pinned tools](../.mise/config.toml) and the complete
[bootstrap prerequisites](../bootstrap/README.md#prerequisites), including Azure
access, compatible Talos document schemas, direct node access and recoverable
application/database backups. Tool discovery is not proof that those
prerequisites have been commissioned.

### Node inventory

| Node  | IP            | MAC (bond member 1) | MAC (bond member 2) | Role         |
| ----- | ------------- | ------------------- | ------------------- | ------------ |
| k8s01 | 192.168.42.51 | 38:ea:a7:91:e3:9c   | 38:ea:a7:91:e3:9d   | controlplane |
| k8s02 | 192.168.42.52 | 8c:dc:d4:ac:7a:e8   | 8c:dc:d4:ac:7a:e9   | controlplane |
| k8s03 | 192.168.42.53 | 00:11:0a:68:bd:70   | 00:11:0a:68:bd:71   | controlplane |
| k8s04 | 192.168.42.54 | 38:ea:a7:90:4b:0c   | 38:ea:a7:90:4b:0d   | worker       |
| k8s05 | 192.168.42.55 | (see template)      | (see template)      | worker       |
| k8s06 | 192.168.42.56 | (see template)      | (see template)      | worker       |

---

### Step 1: Establish the recovery boundary

Verify the state of surviving controllers and etcd, original credentials,
application/database backups and storage ownership before choosing a rebuild.
Do not wipe all controllers, reset storage or regenerate credentials to get past
a failed apply. Recovery of surviving etcd data needs its own approved plan.

For deliberately unconfigured machines, use the approved installer or
[PXE procedure](NETBOOT-PXE.md), then verify the node's Talos API is reachable on
port 50000 and its declared interfaces/bond match the actual hardware. A
configured node requiring a certificate is not an instruction to reset it.

### Step 2: Validate the declared configuration

```sh
mise run //talos:validate
```

This validates every control-plane and worker template with disposable
credentials and a dummy NUT password. It neither contacts Key Vault nor changes
the running cluster. It does not certify backup availability, disk selection,
physical networking or an application's recovery procedure.

The actual layers are `cluster.yaml.j2`, the role patch and
`nodes/<role>/<node>.yaml.j2`; there is no batch `talos/rendered/` output contract.

### Step 3: Verify the original identity and preview privately

The rendering task reads the original native Talos bundle from
`keyvault-kube/talos-secrets` and separately reads the NUT password from
`network-ups-tools`. Its output contains credentials. Keep it out of terminal
logs, commits and chat.

For an already-configured node, inspect a private before/after comparison and
an authenticated dry run, for example:

```sh
mise run //talos:render-config k8s01 |
  talosctl -n k8s01 apply-config --file /dev/stdin --dry-run
```

Unlike the disposable validation task, this render reads live secrets and may
resolve the schematic through Image Factory. A successful dry run is not
permission to apply or reboot. Never use `--insecure` to bypass a configured
node's trust requirements.

If the local client configuration must be recovered, first verify the stored
bundle and preserve a private backup of the existing client file.
`mise run //talos:gen-talosconfig` replaces the repository's `TALOSCONFIG`; it
does not rotate the cluster identity.

### Step 4: Bootstrap only the approved target cluster

```sh
mise run //bootstrap:cluster
```

Read the [stage definitions](../bootstrap/mise.toml) and
[bootstrap guide](../bootstrap/README.md#bootstrap-stages) before confirming.
The inventory comes from all declared node templates, not the default node
selection in a local `talosconfig`.

The orchestration applies node configurations, bootstraps the first configured
controller, fetches a direct-controller kubeconfig, waits for API/node
registration, installs the bootstrap Secrets/CRDs and critical-path charts,
then fetches the final kubeconfig. Workers are included in the node stage and
join when the control plane becomes available; they do not get a separate etcd
bootstrap.

The API readiness checks use control-plane endpoints. Do not send initial
Kubernetes requests to a worker or depend on the Cilium VIP before Cilium is
available. The native bootstrap task handles `AlreadyExists`; it does not use a
local `.private/bootstrap.done` marker.

### Step 5: Verify the resulting platform before restoring applications

```sh
kubectl get nodes
kubectl get kustomizations -A
kubectl get helmreleases -A
talosctl -n k8s01 etcd members
```

Verify all three control-plane/etcd members and all declared nodes, then the
secrets provider, storage, ingress and application-specific recovery gates.
CNI readiness and node registration are different checks; a task completing
does not make data or application recovery complete.

The canonical Kubernetes endpoint is `https://k8s.in.homeops.ca:6443`.
Check its DNS/VIP, certificate SANs and the generated kubeconfig before leaving
direct-controller access. There is no separate legacy bootstrap-endpoint patch
to remove as part of this native workflow.

For an approved change to an existing node, use its individual Talos task after
the private preview rather than rerunning full bootstrap:

```sh
mise run //talos:apply-node k8s01
```

That is an apply, not a read-only check. Roll out and verify one controlled
change at a time; reboot/reset, storage and host-network changes retain their
separate approval requirements.

---

## Secrets management

### Native bundle and placeholder injection are different paths

The Mise tasks use a separate `keyvault-kube/talos-secrets` object containing
the native Talos YAML secrets bundle, not the legacy flat `talos` JSON object.
`bootstrap:gen-secrets` generates and replaces that native bundle after an
explicit confirmation. It writes through stdin and suppresses Azure's response
so the secret is not printed or passed as a command-line value.

**Do not run this task to migrate a running cluster.** Import its original
native bundle unchanged instead; generating a new one changes cluster identity.
`talos:secrets` reads this same object. NUT's `UPSMON_PASSWORD` remains in
`network-ups-tools` and is merged separately into the render context.

The fourteen legacy JSON properties can be reshaped into the native `cluster`,
`secrets`, `trustdinfo` and `certs` fields without generating replacement values.
Validate the resulting bundle with `talosctl gen config --with-secrets`, verify
the generated client's CA is the original machine CA, and compare every stored
value after import. Keep the legacy object unchanged until all consumers migrate.

The root Mise `template` task runs `scripts/akv-inject.sh` after successful Jinja
rendering. The base stage buffers the rendered personal manifests and CRDs
before applying either stream, so a failed producer does not apply partial output.
Both the External Secrets
Azure credentials and Cloudflare tunnel ID retain their existing `azkv://`
placeholders; do not apply those placeholders as literal Secret values.

The retained Talos/bootstrap/infrastructure Just entrypoints cover only their
declared compatibility wrappers and preserve native confirmation prompts.
Removed rebuild/export/rotation recipes have not been recreated. Publishing
Talos templates does not apply machine configuration or install extensions.

`AKV_LOCAL_DIR` is an input to the legacy `azkv://` placeholder injector. It
does **not** make the current `talos:secrets` or NUT reads offline: those tasks
call Azure directly. Do not promise air-gapped recovery by setting that variable.
Prepare and verify a separately approved private offline recovery procedure
before an outage; the removed `export-secrets` recipe is not such a procedure.

### Legacy JSON properties (import reference only)

| Key                                 | Description                  |
| ----------------------------------- | ---------------------------- |
| `MACHINE_CA_CRT`                    | Machine CA certificate       |
| `MACHINE_CA_KEY`                    | Machine CA private key       |
| `MACHINE_TOKEN`                     | Machine authentication token |
| `CLUSTER_CA_CRT`                    | Cluster CA certificate       |
| `CLUSTER_CA_KEY`                    | Cluster CA private key       |
| `CLUSTER_ID`                        | Cluster ID                   |
| `CLUSTER_SECRET`                    | Cluster secret               |
| `CLUSTER_TOKEN`                     | Cluster bootstrap token      |
| `CLUSTER_AGGREGATORCA_CRT`          | Aggregator CA certificate    |
| `CLUSTER_AGGREGATORCA_KEY`          | Aggregator CA private key    |
| `CLUSTER_ETCD_CA_CRT`               | etcd CA certificate          |
| `CLUSTER_ETCD_CA_KEY`               | etcd CA private key          |
| `CLUSTER_SECRETBOXENCRYPTIONSECRET` | Secretbox encryption secret  |
| `CLUSTER_SERVICEACCOUNT_KEY`        | Service account key          |

### Replacing a bundle is not a credential-rotation procedure

Do not generate replacement CAs or overwrite the native bundle to troubleshoot
an authentication failure. `bootstrap:gen-secrets` is an intentional new-cluster
identity operation, not a repair for the existing cluster. Compare the original
trusted bundle and applied configuration privately, then use an approved
Talos-specific recovery or credential-rotation plan if a real mismatch is found.

---

## Troubleshooting

### Node stuck in maintenance after apply

```bash
# Only for a node actually in unauthenticated maintenance mode:
talosctl dmesg --nodes <ip> --endpoints <ip> --insecure
talosctl logs machined --nodes <ip> --endpoints <ip> --insecure
talosctl logs installer --nodes <ip> --endpoints <ip> --insecure
talosctl get addresses --nodes <ip> --endpoints <ip> --insecure
```

For a configured node, use the trusted client configuration without
`--insecure`. The native apply task does not promise automatic log collection;
inspect the reported failure before retrying.

### etcd won't form

```bash
talosctl -n k8s01 etcd members
talosctl -n k8s01 logs etcd
```

### apiserver auth loops

Past symptom: `Authorization error user=apiserver-kubelet-client ... resource=nodes subresource=pods`.
Check the original accepted CA, issued credentials and applied configuration.
Do not replace the secrets bundle or mass-apply machine configurations as an
automatic response to this message.

### kubeprism unhealthy / kubelet EOF to 127.0.0.1:7445

Usually resolves once all etcd members are healthy and apiserver is fully started. Wait 2-3 minutes.

### "wrong" NIC in bond

Cross-check the declared node template under `talos/nodes/controlplane/` or
`talos/nodes/workers/`, the rendered network documents and physical NIC/NetBox
inventory. Use read-only `talosctl -n k8s01 get links` for the actual link state.
The removed `talos/nodes/<node>.yaml.j2` path and old
`machine.network.interfaces` query are not the current source layout.

### Bootstrap reports AlreadyExists

The native Kubernetes bootstrap stage recognizes `AlreadyExists`. Inspect the
surviving etcd/control-plane state before deciding what recovery is needed.
There is no native bootstrap marker to delete, and deleting a local file does
not authorize resetting or reinitializing the cluster.

### Zigbee / Multus IoT network attached but unreachable

Symptom pattern:

- Zigbee pod has `kube-system/iot` on `net1` with expected static IP/MAC
- Zigbee logs show `connect ETIMEDOUT 192.168.70.37:6638`
- `ip addr show net1` in test pod shows `NO-CARRIER`

Quick checks:

```bash
# 1) Confirm multus attachment + MAC pinning
kubectl describe pod -n default -l app.kubernetes.io/name=zigbee | grep -A 35 "k8s.v1.cni.cncf.io/network-status"

# 2) Confirm host VLAN link exists on each CP node
talosctl --nodes 192.168.42.51 --endpoints 192.168.42.51 get links | grep -E 'bond0(\\.70)?'
talosctl --nodes 192.168.42.52 --endpoints 192.168.42.52 get links | grep -E 'bond0(\\.70)?'
talosctl --nodes 192.168.42.53 --endpoints 192.168.42.53 get links | grep -E 'bond0(\\.70)?'

# 3) Confirm VLAN addresses are present
talosctl --nodes 192.168.42.51 --endpoints 192.168.42.51 get addresses | grep -E 'bond0\\.70|192\\.168\\.70\\.'

# 4) Check Talos network-controller errors
talosctl --nodes 192.168.42.51 --endpoints 192.168.42.51 logs controller-runtime --tail 200 | grep -iE 'bond0\\.70|device or resource busy|network is unreachable'
```

Interpretation:

- If `bond0.70` exists but stays `down` and pods on `net1` show `NO-CARRIER`, this is usually an upstream L2/VLAN path issue (switch trunk / VLAN allow-list / native-tag mismatch) rather than multus annotation syntax.
- If `bond0.70` does not exist on some nodes, re-render and re-apply Talos configs for all nodes (CP and worker).

### Omada switch commissioning: VLAN 1 bootstrap, VLAN 99 management

Scope one identified switch and back up its configuration before an approved
reset. Do not reset working devices, change core routing/LAGs, or Forget an
existing controller record merely to clear its displayed status.

1. Make DHCP available on the selected VLAN 1 bootstrap path before adoption.
   The cluster controller has direct attachments at `192.168.0.30` on VLAN 1 and
   `192.168.99.30` on VLAN 99. Verify the actual interfaces and on-link routes,
   rather than assuming discovery crosses the firewall.
2. Stage the site with LAN/default VLAN 1 and the intended management VLAN 99.
   Keep core01's separate default/parking VLAN 4040 and all-tagged PVE links
   unchanged; the core's default VLAN need not match the Omada site's default.
3. Match the switch-facing uplink to the existing core port's wire contract:

    | End                             | Native/PVID | Untagged | Tagged                                 |
    | ------------------------------- | ----------- | -------- | -------------------------------------- |
    | Core uplink using `dual-mode 1` | 1           | 1        | 99 and other required trunk VLANs      |
    | Omada uplink profile            | LAN 1       | LAN 1    | Management 99 and matching trunk VLANs |

    VLAN 99 untagged on the Omada end but tagged on the core end can send the
    management DHCP request into VLAN 1 and retain a bootstrap-subnet address.
    Resolve profile network IDs against current VLAN definitions after renaming
    networks; profile names alone are not proof of membership.

4. Configure the switch's management interface for VLAN 99 and its intended DHCP
   reservation. A VLAN-only site network definition is not proof the management
   handoff occurred. Do not force a VLAN 99 address onto traffic still using VLAN 1.
5. Observe the adoption/configuration timeline in VictoriaLogs. Verify the exact
   device MAC has a VLAN 99 DHCP lease, a fresh management connection to the
   controller's VLAN 99 address, and stable online/consistent configuration across
   repeated checks. A stale IP, a green health score, or an initial adoption-success
   event is not sufficient. Also verify its MAC is learned on the production uplink
   in VLAN 99 and the intended LAG member is forwarding.

Once the saved profile is correct, use reprovisioning if the management connection
is still available rather than repeatedly wiping the device. Any reboot or further
network change needs its own checked scope and rollback. This recipe does not prove
all firmware supports configuration retention during adoption, nor does the newer
tagged-native UI option eliminate the factory bootstrap requirement.

### External printer camera recovery

`cam-fdm01.homeops.ca` routes to fdm01's external Crowsnest service on port
8080; it is not a camera Pod. If the route is accepted but returns 503, check
the direct backend and Crowsnest log before changing the gateway.

The USB camera uses the installed `ustreamer` backend. The previous
`camera-streamer` process exited with code 127 even though Crowsnest detected
the camera. Preserve the existing device, port, resolution and frame-rate
settings when selecting an alternate backend. Keep a verified configuration
backup, require an idle printer with both heater targets at zero, and restart
only Crowsnest through Moonraker's service API, not Klipper or the host.
This restores the existing MJPEG client path; it does not repair the former
capture binary or certify WebRTC.

Verify actual `image/jpeg` snapshot bytes and 1920x1080 frame dimensions both
directly and through HTTPS, plus the native backend's online state. A requested
maximum frame rate is not proof of the observed capture rate. Confirm the
printer remains Ready/idle with unchanged heater targets, then check the next
Gatus result. The host configuration is not Flux-managed; retain its
`crowsnest.conf.nov19-backend-backup` rollback copy.

### Frigate camera stream failures

Check `/api/stats` and go2rtc's `/api/streams` from inside the Frigate container.
A healthy main-stream producer does not prove that the separate detection
substream works. A `404` on RTSP `DESCRIBE` can mean that the selected camera
substream is disabled; it is not proof of a VLAN fault or bad credentials.

Use the bundled `ffprobe` under `/usr/lib/ffmpeg/` to verify the exact subtype,
codec and dimensions without printing password-bearing URLs. Cam01 and cam02
currently provide their 1280x720 detection feeds on subtype 2, including cam03.
Keep the go2rtc URL and Frigate's declared detection dimensions consistent.

If Home Assistant has Frigate devices but missing camera entities, inspect its
entity registry and camera-platform startup errors before changing codecs.
Frigate integration 5.15.4 passes the deprecated `via_device` parent link;
Home Assistant 2026.11.1 rejected cam02/cam03 entity creation with this error.
The GitOps `install-frigate-integration` init container pins 5.15.6, including
the upstream `via_device_id` compatibility and parent-lookup fixes. HACS does
not own this installation. Preserve the existing config entry, device registry
and PVCs; verify all three camera entities and actual live-stream playback after
the Home Assistant rollout, not only healthy Frigate producers.

For USB Coral troubleshooting, check the loaded `/api/config` detector type,
`/api/stats` inference time and the detector process's open `/dev/bus/usb` file
descriptors. CPU utilization reported for that process does not mean inference
uses the CPU. NFD labels identify USB devices but do not allocate them; this
workload uses the mounted USB bus. USB Corals do not require the PCIe
`gasket-driver` extension or `/dev/apex_*`.

Frigate+ model selection is separate from accelerator discovery. An empty
`/api/plus/models` catalogue does not mean a Coral is unsupported. Select a
Frigate+ YOLOv9 `edgetpu` variant for Coral, and verify that the account's
catalogue supplies a compatible model before changing the deployed model.
After a configuration rollout, require advancing frame counts and approximately
5 camera/process FPS on every enabled camera, not only a Ready pod.

Camera web access is separate from RTSP. Test explicit HTTP and HTTPS before
changing browser security or network configuration. An HTTP-only camera and a
browser's cached HTTPS upgrade can produce different results across browser
profiles; do not clear parent-domain HSTS or disable IPv6 as a generic repair.

Frigate's existing `init-config` step preserves `/config/.jwt_secret` with
UID/GID 1000 and mode 0600 so the ordinary non-root mover can read it. An
existing value is never replaced; a missing file is initialized using Frigate's
own `secrets.token_hex(64)` scheme. Empty files and symlinks fail explicitly.
This avoids enabling privileged movers for the entire `default` namespace or
making the secret group/world-readable. File errors must fail the backup, not
silently produce a supposedly complete snapshot.
Verify `filesFailed: 0` and the protected file's presence after an isolated
restore before declaring the backup repaired.

### Home Assistant MCP compatibility

The `Home Assistant MCP compatibility` CI job checks the digest-pinned MCP
release's upstream `hacs.json` minimum against the Home Assistant image pin.
Missing metadata, an unrecognized version, or a tag/digest mismatch fails
closed. Upgrade Home Assistant first when the minimum increases; do not merge
an incompatible MCP update. The `hass-mcp` Flux Kustomization also waits for
the Home Assistant Kustomization at the same source revision, including its
HelmRelease health check, before applying an MCP update. Confirm the live
Home Assistant rollout is ready; a Git pin alone is not proof of deployment.
For a downgrade, first deploy and verify the older compatible MCP release in
a separate change, then downgrade Home Assistant; a simultaneous rollback
would otherwise apply Home Assistant first.

### OTBR network RCP recovery

For the network-connected SLZB-06M, verify its native **Connection mode**, not
just the Ethernet link sensor. USB mode leaves the web UI reachable but closes
the RCP TCP listener, preventing the socat startup dependency and OTBR agent
from starting. The resulting liveness-kill loop can end in exit 137 without
an OOM.

Use the existing authenticated SMLIGHT integration to confirm the target,
connection mode, Thread firmware, serial port and baud rate. Restore Ethernet
mode through the device's supported settings interface; apply a required
controller restart without flashing/resetting the radio or replacing its
Thread dataset. Preserve the OTBR PVC. Verify the mode survives the restart,
Home Assistant can reach the OTBR REST API, and `/node/state` becomes
`leader`, `router` or `child`; HTTP readiness while `detached` is insufficient.

### Home Assistant Eufy integration and parked bridge

The current video path uses the already-configured **Anker eufy Home Security**
integration (`eufy_home_security`). It connects to the HomeBase directly and
needs neither a bridge host/port nor another account setup. Preserve its existing
config entry and entity identities when diagnosing video.

The three similarly named integrations are not interchangeable. The legacy
**Eufy Security** client (`fuatakgun/eufy_security`, domain `eufy_security`)
expects `bropat/eufy-security-ws`. The retained `mega-yfue/ha-eufy-sdk-bridge`
instead requires its matching `mega-yfue/ha-eufy-sdk` client (`eufy_sdk`),
which is not the installed legacy client. Neither bridge is required by the
active native integration. A Beta label alone does not establish whether
video works; the legacy client's own README calls it deprecated Alpha.

The unused SDK bridge is deliberately parked at zero replicas with its
Service and HTTPRoute disabled. Its original data claim, credential wiring and
backup policy remain for rollback; no inactive network endpoint is advertised.
Re-enable the Service, workload and route only for
an SDK-compatible client; that does not make the legacy integration compatible.
Do not delete its claim or run competing account logins merely to clear an alert.

A re-created Service can receive a different ClusterIP; use its internal DNS
name, `eufy-bridge.default.svc.cluster.local`, after explicitly re-enabling it.
A friendly gateway hostname does not expose Service port 3000. Containers share
`127.0.0.1` only within the same Pod, not merely on the same node; colocation
is unnecessary for the native client.

The Eufy bridge's ExternalSecret creates `eufy-bridge-secret`; its container's
`envFrom.secretRef` must use that exact name. A Ready ExternalSecret does not
prove that a workload references its target. Check the pod's waiting reason:
`CreateContainerConfigError` naming a missing Secret is not a Talos boot fault.
Verify the existing claim identity, native `/healthz` and actual device
connectivity separately; do not print the credential values.

The legacy Eufy Security integration speaks a different WebSocket protocol from
the SDK bridge on `/ws`; a reachable port or changing DNS to an IP does not make
them compatible. Before parking the bridge, the legacy root WebSocket handshake
failed identically through Service DNS and ClusterIP while `/ws` connected.
The host field accepts a string; its IP-address label is not an IP-only validator.
Verify the native integration's live P2P session is connected and authenticated,
and its camera entities are available. These are control-plane checks, not video
acceptance. On November 19, all four cameras produced decodable HLS video and
subsequently rendered real video in an authorized browser WebRTC receiver:
two H.264 and two HEVC/H.265. No live-quality or recording-quality changes were
needed. Check HEVC support separately for WebRTC and HLS/MediaSource; the test
browser supported HEVC WebRTC but not HEVC MediaSource. Do not downgrade
recording quality merely because one player cannot decode a codec.

The storage-mode `dashboard-camera` dashboard now appends four
`custom:eufy-camera-card` live views without changing the three original Dahua
sections. The native integration already registers its card resource; do not
install another plugin or duplicate that resource. The cards use
`auto_live: "off"`, `live_on_detection: false` and `live_seconds: 90`, with
camera preloading disabled. They default to timed, manual live views rather
than continuously waking battery cameras. Advanced settings and history are
hidden on this video dashboard, not removed from the integration.

Write dashboard changes through the Lovelace API with a fresh config hash and
retain the original config for rollback; do not edit `.storage` directly.
Verify the saved cards, preserve the Dahua sections, then check the
authenticated dashboard itself for rendering and Live-button playback. A
separate browser media test proves decoding and transport, not dashboard
layout. Stop test consumers and confirm the native media slot is empty and
extra live sessions return to zero.

The IoT Multus attachment uses source-based routing. A socket bound to `0.0.0.0`
does not select that source first: without explicit main-table routes, Eufy's
UDP discovery to `255.255.255.255:32108` leaves through Cilium. Home Assistant's
existing routing init container restores only the IoT connected subnet and
limited-broadcast routes through `net1`, using its reserved IoT source address;
the default route remains on `eth0`. Verify `ip -4 route get 255.255.255.255`
and an IoT destination both select `net1`, then check actual HomeBase session
connectivity and entity availability. Do not colocate bridge and Home Assistant
Pods or change firewall rules to compensate for the wrong outgoing interface.

### Rook upgrade acceptance

A successful operator HelmRelease upgrade does not mean its daemon rollout has
finished. A Rook chart/operator patch can replace OSD Pods without upgrading
Talos or changing the pinned Ceph runtime. Warn before the storage-maintenance
window and follow the operator's native safe-to-stop checks; temporary
OSD-down notifications can occur during the sequential rollout.

Before any further disruption, require the intended daemon rollout to finish,
all OSDs up/in, monitor quorum, healthy CephFS and all PGs active+clean. Match
related Prometheus alert intervals to the actual Pod/operator timeline and
confirm current Alertmanager state. Do not equate operator readiness with
storage readiness, infer a node upgrade from an OSD restart, or silence alerts
instead of checking recovery. A newly persistent fault needs its own diagnosis.

`CephNodeDiskspaceWarning` uses node-exporter filesystem forecasts, not OSD
capacity. Its Helm post-renderer excludes read-only filesystems, including
mounted backup images, while keeping writable-host warnings. The patch tests
the rendered group/rule identity before replacing its expression; re-render it
when upgrading Rook so a changed rule layout cannot target another alert.
Check instance, mountpoint, read-only state and native Ceph health before
planning capacity remediation. Do not delete backup data to silence this rule.

### Shared RBD client read-only recovery

`emergency_ro` is ext4's protective response to an I/O failure. Healthy Ceph
servers do not reset a failed node client or make an aborted journal writable.
Inspect native mount options and actual application writes; Ready pods and
HTTP 200 responses are insufficient.

1. Verify Ceph quorum/OSDs/PGs and current network stability. Map affected RBD
   devices to PVCs and compare `/sys/block/rbdN/device/client_id`. Include
   apparently writable mappings sharing the failed client.
2. Record replica counts, PVC UIDs/PV bindings and every reconciliation pause.
   Hold the affected Flux Kustomizations/HelmReleases, operator owners,
   autoscalers and backup scheduling. Take CSI checkpoints of the original
   claims; check StatefulSet claim retention before scaling down.
3. Stop all consumers of that client normally, including shared-PVC workers.
   Wait for pods to exit and for its kernel RBD devices/mounts to disappear.
   Do not force-unmap, delete PVCs, change Ceph keys or reboot healthy nodes.
4. Restore the original replica counts. Verify live watchers, absence of
   `emergency_ro`, database integrity and committed application writes. Exercise
   a fresh mapping on the original node with an isolated synthetic write test.
5. Restore every held reconciler, autoscaler and schedule, preserving prior
   values rather than blindly enabling everything. Keep rollback checkpoints
   until data verification is complete, and check alerts and backups again.

If normal unmount or CSI filesystem checks fail, preserve the checkpoints and
collect the exact error before escalating. Filesystem repair or a forced reset
is a separate approval boundary. Do not mount an unhealthy filesystem writable
or disable ext4's protection to hide the failure. The original trigger must be
established from retained kernel, Ceph and network evidence; a successful
remount alone does not prove which network/authentication event caused it.

An unused RBD mapping can remain busy after the CSI global mount is unmounted
if another container inherited that mount in a private namespace. The log
collector formerly mounted all of `/var/lib`, including unrelated CSI staging
mounts. Talos needs only `/var/log` for pod logs; keep the collector's separate
`/var/lib/vl-collector` spool mount, not the broad parent mount. Use
`findmnt -N <pid>` to identify an actual retained mount before restarting any
consumer. A graceful restart of the exact collector releases its namespace
without deleting its host-backed buffer. Verify ordinary unmap succeeds, the
original claim is retained, and real Prometheus queries work; never replace
this diagnosis with forced unmapping or a node reboot.

### Omada 6.4 upgrade prerequisites

Start and verify the latest 6.3 controller before considering 6.4. Require the
live data volume's `db/upgrade_precheck.json` to report
`ecspv1_device_count: 0`; never set `SKIP_6_4_UPGRADE_PRECHECK` to hide devices
that need firmware updates. Preserve a recent native controller configuration
backup and the external database's tested restore path.

The upgrade HTTPS port is now 8044, separate from management HTTPS on 8043.
Both the container setting and the device-reachable Service must expose it.
Use `/api/info`, not the removed `/login`, for readiness. App-template Service
port names must use hyphens rather than underscores, and numeric probe/Service
port anchors must remain integers even when also reused as environment values.

Use the management health endpoint for startup and liveness too; app-template's
first inferred TCP port is an adoption port, not a controller-startup contract.
Keep CPU burst headroom: a 200m limit throttled every measured CFS period and
made Spring startup exceed Helm's five-minute action timeout. The container
retains its 2Gi memory ceiling, a CPU request and a bounded startup window;
the Helm action timeout must also accommodate startup and graceful shutdown.

The pinned 6.4 image is a beta. The image maintainer documents external MongoDB
4.0 through 8.0, while this installation uses 8.2.7. This combination was
qualified locally by restoring both databases and controller data into a
tokenless, network-denied test Pod, then verifying the real 6.3-to-6.4 migration,
authentication, controller identity, health endpoint and 8044 listener.
Local qualification does not change the vendor's support matrix.

Renovate uses an Omada-only regex versioning rule for `beta-MAJOR.MINOR.PATCH.BUILD`
tags. Docker's default versioning does not recognize that prefix. Beta updates
remain manual-merge proposals; detection is not approval for controller migration.

Before upgrading, preserve a fresh logical archive and cold CSI checkpoints of
both claims while the controller and database are gracefully stopped. Keep
claim identities and record every temporary reconciler, schedule and replica
hold. Temporarily prevent Helm automatic rollback during a database-changing
controller upgrade: starting an older binary against migrated data is not a
rollback plan. Restore the original remediation policy and every hold only
after the new version is healthy. Do not downgrade MongoDB or bypass the device
precheck to force compatibility. Private archive exports and temporary test
credentials must never be committed or published.

### Matter Server dashboard

The server needs startup CPU burst capacity even when steady-state demand is
small. A 25m CPU limit left the 1.6.1 process fully throttled before it could
serve health checks, exhausting Helm/startup deadlines and even rollback
readiness. The 500m limit is a ceiling, not a reservation or steady-state target.
Preserve the original external claim and verify a completed backup before a
normal controller retry; do not force Helm or replace Matter fabric storage.

The Matter.js dashboard is already included and enabled by default in 1.6.0,
served at `https://matter-server.homeops.ca` through the internal gateway.
`--production-mode` makes its WebSocket use that reverse-proxy origin. Require
the HTML, JavaScript bundle, `/health` version and read-only WebSocket handshake
to work before reporting it available; a healthy pod alone is insufficient.
Network and cluster-specific panels appear only when suitable devices are
commissioned. Do not enable test-network DCL/OTA exceptions, change fabric
credentials or expose this control API publicly merely to populate the UI.

Home Assistant and both memory backends use write-aware readiness checks.
Grafana keeps its native HTTP check and adds a small storage-readiness
container. They create, flush and remove only temporary files on their own
data volumes, without modifying application records. Nonblocking locks prevent
overlapping probes from launching more writes while an earlier probe is stuck
in kernel I/O. Failed readiness exposes the fault; it does not pretend that a
container restart can repair a shared node client.

### Grafana operator dashboards

PR CI fetches added or changed `GrafanaDashboard.spec.url` downloads on a hosted
runner and rejects HTTP failures, invalid JSON and non-dashboard payloads.
The guard handles multi-document YAML and preserves unchanged URL references;
its tests are part of Automation Guardrails. This proves download/parse
compatibility, not that every PromQL query has data or that a panel is correct.
Validate native import status and affected panel queries after a revision update.

Renovate's repository-wide lookup warning is not necessarily about the package
in the PR. Read the Dependency Dashboard's exact affected path and test its
registry namespace. The Proxmox MCP publisher moved to `im-xiangda-li`; the
namespace correction retains the verified `v0.7.4` digest and native permissions.

Grafana's browser OAuth consumer uses its app-owned Authentik provider. Restore
the identity and Vault-backed client ID/secret plus the private legacy-subject
mapping before reconciling the instance; see
[Grafana OIDC setup](./AUTH-ARCHITECTURE.md#grafana-oidc-setup). Preserve existing
Grafana users, local roles, service-account tokens and administrator recovery.
Never enable email lookup or regenerate immutable subjects as a login repair.
Human MFA/login/logout validation is separate from machine redirect and token
endpoint checks.

`Login failed / User sync failed` together with `attempt to write a readonly
database` is an application-storage failure, not proof of an IdP/password error.
Check the actual data mount for `emergency_ro`, RBD watcher/client health and
native database writes. Do not switch issuers, reset users or replace a PVC as
login recovery. A watchless shared node client needs the approved coordinated
remount procedure; restarting one container or clearing a blocklist alone can
leave the poisoned client in place.

Dashboard datasource names and generated UIDs are different. Keep datasource
variables/runtime substitutions wired through Grafana Operator instead of
hardcoding a generated UID into imported JSON. Preserve pinned dashboard
provenance and validate the variables and actual panel queries after import.

The CloudNativePG dashboard selects `cnpg_cluster`, not Prometheus's estate-wide
`cluster` label. All three database clusters need their own healthy PodMonitor;
Kritika's database permits only Prometheus on TCP 9187. A single-instance cluster
has primary metrics but legitimately no replica series. External Secrets'
error-only panels can be empty when there are no errors; that alone is not
broken collection. Check real metrics before adding success-shaped zeros.

For Omada, verify the exporter can authenticate to the current controller and
its selected site before changing dashboard filters. A healthy `/metrics`
endpoint alone does not prove that device/client series are fresh.

### Speedtest dashboard collection

The speedtest exporter measures on `/metrics`; `/` is the safe non-measuring
HTTP check. Do not repeatedly open `/metrics` to diagnose a blank dashboard.
Inspect Prometheus's target health, last scrape/error and actual metric
history before editing the imported dashboard or datasource.

The exporter uses a ServiceMonitor to scrape Pod endpoints, not its Service
VIP. From the Prometheus Pod, the Service VIP timed out even on the safe
HTTP path while the direct Pod endpoint responded immediately; no
cluster-wide Cilium or network-policy change was made to repair collection.
Keep the stable `job` and `instance` labels for existing dashboard selections.
Drop Kubernetes rollout labels from stored measurements so a restarted Pod
does not become another logical internet connection. Current-value panels
use instant queries; history panels group the same `job`/`instance` across
older rollout labels without deleting those measurements.

`SPEEDTEST_CACHE_FOR=3600` keeps real measurements approximately hourly;
two-minute scrapes collect the cached result between measurements so the
series do not disappear behind Prometheus's five-minute lookback. A
90-second CLI deadline fits inside the 110-second scrape deadline and
two-minute interval. Recreate deployment strategy avoids two independent
measurement caches running during a rolling update.

These are last-measured values, not continuous link-throughput readings.
Restarting the exporter resets its in-memory cache; the next normal scrape
performs a measurement. Validate that the selected target is healthy and
the dashboard's variables and real panels have data. Do not fabricate
success-shaped values when a measurement fails.

The dashboard preserves upstream 13665 revision 4's UID/layout in a
ConfigMap, with a runtime `DS_PROMETHEUS` datasource variable. Its ConfigMap
disables Flux substitution so Grafana resolves that variable to the actual
datasource UID. Operator substitution of the literal name `prometheus`
does not perform that lookup. Keep its folder and existing dashboard owner.

The read-only exporter needs its emptyDir mounted at
`/home/speedtest/.config`, its actual home configuration directory. Mounting
`/.config` leaves Ookla unable to save its settings; do not make the entire
root filesystem writable as a repair.

### SMTP and model-key policy recovery

Maddy's public image needs no registry pull credentials. Inspect the failed
pull, Pod and ServiceAccount references before changing mail configuration;
retired registry credentials can produce a 403 even for a public image.
An EHLO/NOOP check must not send real mail or weaken SMTP authentication.

LiteLLM's key-policy controller retries bounded read-only lookups for transient
HTTP/transport failures. Exhausted retries remain failures; writes and key
creation are not retried blindly. Require a new native CronJob success and
preserved policy before treating an older failed Job as obsolete history.

### Kritika pilot recovery

Keep the application/tools image digests paired through the pinned chart.
For the 0.0.118 upgrade, remove retired `review.replies` and validate the actual
application configuration. Confirm native UI assets, login/logout/session
revocation, indexed generation and isolated runner behavior; a proxy's HTTP
response is not a human-login or review-publication test.

The 0.0.125/0.0.126 upgrade contains one-way database migrations: model slots
become provider/account-scoped, existing ephemeral leases are discarded, and
historical hourly-limited follow-ups become ignored entries with their reason
preserved. Wait for native review/model work to be idle, verify a completed
consistent database backup and rehearse the exact migrations in a rollback-only
transaction. Record all claim identities and existing reconciliation/remediation
settings. Temporarily hold only the app Kustomization and use
`RetryOnFailure` without automatic downgrade before advancing the pinned OCI
chart; the global remediation patch otherwise enables rollback. A successful
migration makes an image-only downgrade unsafe. After native configuration,
schema, paired images, isolation and repository-policy checks pass, restore
every recorded hold and remediation setting. Do not restore or replace a
production PVC without the separate storage approval.

The running pilot uses a separate `kritika-db` PostgreSQL cluster with separately
mounted VectorChord/pgvector extensions. A standard PostgreSQL base image does
not remove that dependency: its major version, extension bundle and library/
control paths must remain compatible. Do not merge a primary-image-only major
upgrade while the mounted extension image and paths still target the old major.
The verified 1.30.2 operator support table lists PostgreSQL 15–18, not 19.
The old TensorChord scratch image is not the only extension source:
`ghcr.io/home-operations/vchord:1.5.0` includes native PostgreSQL 15–19 libraries,
as used by the reference deployment's image catalog. That does not qualify
PostgreSQL 19 on the installed operator. Operator support, extension compatibility
and real-data recovery remain separate prerequisites.

For an approved extension upgrade, quiesce application work, preserve a
consistent PostgreSQL 18 restorepoint, install the PG18-native library and
restart PostgreSQL before updating the database extension. The supplied SQL
scripts provide the 1.1.1→1.5.0 path; verify existing vector indexes before a
separate PostgreSQL major upgrade. Some historical halfvec or damaged graph
indexes require rebuilding. Native binary/SQL tests and a stopped data-directory
copy are not production backup/WAL recovery qualification and do not recover
writes made only on the newer major. Do not select PostgreSQL 19 merely because
its container image exists or the reference cluster uses it.

Backup, byte/claim budgeting and restore preparation can advance without
changing production.
An isolated logical-restore rehearsal does not require another application PVC:
use a tokenless, restricted PostgreSQL Pod with bounded `emptyDir` storage, the
same major/extension images and loader paths, loopback-only listening and a
deny-all NetworkPolicy. Precreate the declared `kritika` and `kritika_app` roles
and empty target database. Point a native Restore's `source.snapshotRef` at a
completed backup and `target.streamExec.fileName` at `kritika.dump`; select only
the test Pod and run `pg_restore --single-transaction --exit-on-error --no-owner
--no-acl` into that database. `mover.cache.mode: Ephemeral` avoids consuming the
remaining persistent-cache slot. Budget both test containers' compute/storage
limits against the namespace quota before starting.

Snapshots finish as `Succeeded`; stream Restores finish as `Completed` with
Ready=True/reason `RestoreSucceeded`. Do not assume their phase names match.
Verify real restored rows, extension versions, a vector operation and valid
indexes; compare every original PVC UID and binding. Retain the backup and
redacted receipt, then remove only the owned test Restore, Pod and policy.

Do not attach, reinitialize or delete the original held `kritika-postgres-1`
volume as startup recovery. Verify Kritika's five Kustomizations, the shared
`ai/ollama` and `ai/ollama-models` stages, its HelmRelease and the database are
Ready before investigating the application.
The namespace allows five PVCs within a 25Gi aggregate storage ceiling.
The held 10Gi database, running 5Gi database, retired 2Gi embedding cache and 2Gi backup
cache use four claims and 19Gi, leaving one claim slot and 6Gi of requested-byte
headroom. Budget a parallel database and its recovery/cache needs together,
preserving the held original volume rather than freeing it to make a plan fit.
This does not authorize creating or replacing a production volume.
The retired `kritika-embeddings` cache remains prune-fenced until its separate
deletion is approved; removing its server does not free those storage bytes.
The owner permits maintenance downtime for the singleton `kritika-db` and
`litellm-db` pilots: both declare `enablePDB: false` through CNPG rather than
patching operator-owned budgets. Eviction can take their applications offline
until the database returns; LiteLLM's node pinning also keeps it pending while
its selected node is cordoned. Reassess protection before adding replicas.

Before a manual review, compare Kritika's stored pull-request head with the
forge's current head. The rerun action queues the stored head; an automatic
review filter can leave it stale. A record-only pull-request metadata update
refreshes it without enabling automatic reviews. Verify the queued job's
`head_sha`, not only the dashboard's green status. Do not rewrite review
history or enable automatic reviews merely to refresh metadata.

The signed webhook guard must forward `pull_request_review_thread` so native
finding dismissals follow owner-resolved threads. After a blocked event is
fixed, replay the state transition through GitHub and verify the native
dismissal; resolving a GitHub thread alone does not prove synchronization.
Missing source visibility is a review limitation, not proof of a code defect.

The repository-policy Job reruns its transactional, idempotent SQL when its
image or template changes. Its resource-scoped Flux `force: enabled` annotation
allows replacement of that stateless Job; do not extend forced replacement to
database resources or PVCs.
Six retries within a fifteen-minute deadline allow the singleton primary and DNS
to recover during concurrent image rollouts. If a run has already reached
`Failed`, verify the primary accepts connections, retain the failed Job's logs,
and recreate only that terminal stateless Job with a UID precondition before
reconciling its Kustomization. Verify successful completion and the installed
repository guards; do not enable reviews or remove access restrictions to
recover this installer.

The repository policy permits explicit dashboard opt-in for public
repositories under the existing approved GitHub owner. It does not activate
all discovered repositories, accept private repositories, or enable automatic
reviews. The signed webhook gate enforces the same public-owner boundary.
Changing only the UI or webhook cannot override the database's `turned_on`
guard; verify both layers when a repository switch silently resets.

An index job cancelled with `no embedder is configured` is a real configuration
gap, not a GitHub App permission failure. Check the shared `ai/ollama` service,
its `ollama-models` initialization stage and the configured local 384-dimension
embedder. Require a completed native `index_runs` generation with nonzero chunks,
not merely a Ready server or a discovered repository. The monthly token ceiling
includes local indexing; the per-review bound is separate. Automatic PRs skipped
with reason `filter` are deliberately held until an approved manual test.

Bootstrap is ordered: `ollama` waits for the server API, then `ollama-models`
pulls the shared chat and embedding models, and only then can Kritika start
using them. Do not make the server wait for a model whose bootstrap is waiting
for that server.

The one-time `kritika-isolation-check-v1` commissioning Job completed on
2026-11-12; its Job and child Kustomization are retired from GitOps. Do not
recreate that synthetic check on image updates or treat its historical completion
as certification of current native runners. Revalidate a current native Job
after runner, chart or network changes; the chart admission policy and the
runner/network controls remain the enforcement mechanisms.

The private dashboard has both Authentik and native application login.
Only signed `POST /hooks/github` callbacks are publicly routed; unsigned requests
return 401 and public dashboard/API requests return 404. Endpoint readiness does
not mean GitHub delivery or real reviews have been enabled. Do not recover model
quota/capacity errors by enabling paid fallbacks, or silently enable repositories,
automatic reviews or the owner's webhook. See
[the verified pilot and first-review gate](AI-WORKFLOW.md#kritika-bounded-free-only-pilot)
for credentials, local network-path constraints and owner-authorized testing.

### Flux artifact bootstrap and recovery

The Flux operator and instance share `kubernetes/apps/flux-system/flux-operator`,
with their resources under `app/` and `instance/`. Bootstrap Helmfile reads
inline chart sources and uses the `path: flux-operator/instance` release label;
the remaining standalone bootstrap sources are supported too.

On an existing cluster, first reconcile both Flux Kustomizations from the
`flux-system` GitRepository with source-watcher enabled. Flux Operator enables
the controllers' `ExternalArtifact` feature gate automatically. Wait for source-watcher
and its ArtifactGenerator CRD before enrolling `artifactgenerator.yaml`. Verify
`flux-system/flux-operator` ExternalArtifact is Ready, then switch the operator
and instance Kustomizations to that artifact. Other applications can continue
using GitRepository until migrated individually.

If source-watcher is unavailable, temporarily point both Flux Kustomizations
back at `GitRepository/flux-system` to deliver the repair. Preserve Azure Key
Vault/External Secrets access and the distribution pin. Konflate has been retired; use Flate for
deterministic rendering and Kritika for reviews, not as interchangeable checks.

### Dependency rollout compatibility

LiteLLM's Python proxy and Prisma/Node bootstrap share the container memory
budget. The gateway reserves 1Gi with a 2Gi ceiling after measured startup
imports alone approached 1Gi. It is stateless and has no node pin; keep database
and cache placement separate so gateway reservations do not starve their movers.

Radarr and Sonarr explicitly request 1Gi each while retaining their 4Gi ceilings.
Without a memory request, Pod defaulting reserves the entire limit; this starved
the hostpath-pinned LiteLLM and PDM backup movers on `k8s06`, which need 128Mi each.
Check allocated requests on the cache node and require a fresh native
`Succeeded` Snapshot with a Kopia ID after recovery, not merely a Ready policy.
Recover scheduling rather than deleting failed backup history to clear alerts.

Authentik's blueprint and Grafana-subject helper images must match the pinned
server chart version. They import the server's Django models directly; updating
only the helpers can require tables that the running server has never migrated.
CI checks this alignment. Do not recover the helpers by migrating the identity
database ahead of its server.

For NUT digest rebuilds, verify the image's `nut` account and keep the container
UID/GID and runtime-volume `fsGroup` aligned. A healthy rollback does not mean
the desired digest deployed successfully.

Orb Agent 2.18 chooses free loopback ports for backends without an explicit
port. The SNMP discovery backend explicitly uses 8070 here because its readiness
probe checks that port; do not remove the setting independently of the probe.

### Retiring terminal failure records

Archive failed Job or backup records only after a native successor succeeds.
Never remove a successful backup to clear an alert; preserve backend snapshot
IDs, source volumes and their bindings.

For a raw Kubernetes DELETE with a JSON `DeleteOptions` body, put
`"dryRun": ["All"]` in that body. A URL-only `?dryRun=All` is ignored when the
body supplies the options in this cluster. Verify that a preview leaves its
target present, and keep UID preconditions on the real deletion.

### Container OOM notifications

Correlate the terminated container, node kernel cgroup and Prometheus restart
history before increasing resources. `CONSTRAINT_MEMCG` identifies a container
budget failure; available node RAM can remain plentiful. A deleted old pod's
missing status does not erase its historical OOMs.

Autobrr has a 1536Mi container limit, a 768MiB Go soft memory limit and a 256Mi
request, leaving headroom outside the managed heap. Verify the runtime's reported
memory limit, RSS and restart count after rollout. This is mitigation for measured
cgroup OOMs, not proof that an upstream leak is fixed; verify across the natural
six-hour refresh (including 06:00 UTC), not only an idle interval. Do not trigger
release cleanup, downloads or tracker operations just to generate load.

### Multus macvlan NAD VLAN sub-interfaces missing (VLANs 1, 50, 70, 90)

All nodes k8s01–k8s06 should have `bond0.1`, `bond0.50`, `bond0.70`, and `bond0.90` sub-interfaces for macvlan NADs (IoT/Zigbee, blackbox-exporter-vpn, Omada Controller, etc.).

Expected static IP assignments per node:

| Node  | VLAN 1 (bond0.1) | VLAN 50 (bond0.50) | VLAN 70 (bond0.70) | VLAN 90 (bond0.90) |
| ----- | ---------------- | ------------------ | ------------------ | ------------------ |
| k8s01 | 192.168.0.11/24  | 192.168.50.11/24   | 192.168.70.11/24   | 192.168.90.11/24   |
| k8s02 | 192.168.0.12/24  | 192.168.50.12/24   | 192.168.70.12/24   | 192.168.90.12/24   |
| k8s03 | 192.168.0.13/24  | 192.168.50.13/24   | 192.168.70.13/24   | 192.168.90.13/24   |
| k8s04 | 192.168.0.14/24  | 192.168.50.14/24   | 192.168.70.14/24   | 192.168.90.14/24   |
| k8s05 | 192.168.0.15/24  | 192.168.50.15/24   | 192.168.70.15/24   | 192.168.90.15/24   |
| k8s06 | 192.168.0.16/24  | 192.168.50.16/24   | 192.168.70.16/24   | 192.168.90.16/24   |

```bash
# Verify all VLAN links on all nodes
for node in 192.168.42.51 192.168.42.52 192.168.42.53 192.168.42.54 192.168.42.55 192.168.42.56; do
  echo "=== $node ==="
  talosctl --nodes $node --endpoints $node get links | grep -E 'bond0\.(1|50|70|90)'
done

# Verify addresses on a specific node
talosctl --nodes 192.168.42.51 --endpoints 192.168.42.51 get addresses | grep -E '192\.168\.(0|50|70|90)\.'
```

If sub-interfaces are missing after applying config, re-render and re-apply:

```bash
mise run //talos:render-config k8s01 | talosctl apply-config --nodes 192.168.42.51 --file /dev/stdin
```

### NVMe-backed OSD reports zero capacity or no BlueStore label

A namespace reporting zero bytes, a dead NVMe controller, or a controller absent
from PCI enumeration is a hardware-access problem first. `No valid bdev label`
against a zero-size device does not prove that the original BlueStore metadata
was erased. Do not purge/recreate the OSD, rewrite labels, or delete PVCs/PVs as
a shortcut.

1. Verify the remaining Ceph placement groups are active and clean and monitor
   quorum is healthy. Record the original OSD UUID, cluster FSID, replica count,
   and persistent PVC identities; identify the boot disk separately.
2. Wait for in-flight Kopiur backups to reach **Succeeded**, not merely
   **SourceStaged**. A staging clone can have node affinity, so cordoning its
   node while its mover is pending can fail the backup without losing the
   original data PVC.
3. Keep controller-reset attempts bounded. If supported resets cannot recover
   the device, plan a genuine AC removal using the verified, dedicated outlet.
   `talosctl reboot --mode=powercycle` bypasses kexec but is still a firmware
   reboot, not proof that the NVMe power rails lost power.
4. Hold only the failed OSD, drain its node through normal evictions/PDBs, and
   verify application volumes are unmounted. Follow the
   [PDU safety checks](./OOB-MANAGEMENT.md#safety-features): BIOS Last State and an
   unavailable WoL link require quiescent, powered-on firmware staging rather
   than assuming a powered-off node will boot when its outlet turns on. Record
   the single power request before sending it; never blindly repeat a timeout.
5. After power returns, discover the actual device again. Require full capacity,
   native SMART health, and read-only verification of the **original** BlueStore
   OSD UUID and cluster FSID before restoring its replicas and uncordoning.
6. Require all configured OSDs up/in, all placement groups active+clean, sustained
   pod readiness, and no new controller timeout/reset errors. Re-run any
   maintenance-interrupted backups and verify their successful snapshot IDs.
   Preserve crash evidence; acknowledge only the exact resolved crash after
   recovery is stable, not all crashes to make health appear green.

### CephNodeNetworkBondDegraded on k8s06 / `enp1s0f1`

Known-good desired state in Git:

- `talos/nodes/k8s06.yaml.j2` defines `bond0` as 802.3ad/LACP over `enp1s0f0`
  and `enp1s0f1`.
- The saved core01 config maps `k8s06-enp1s0f0` to `ethernet 1/2/8` and
  `k8s06-enp1s0f1` to `ethernet 2/2/8` in dynamic LAG `k8s06`.

If `CephNodeNetworkBondDegraded` fires for `192.168.42.56:9100` and
`enp1s0f1` is still down after `no deploy` / `deploy` on the core01 LAG, treat
it as a secondary-path physical/link fault rather than a GitOps drift issue.
The LACP and VLAN intent in Git is already correct; repeatedly redeploying the
LAG will not restore carrier if the NIC, cable, transceiver, or `2/2/8` switch
path is down.

Read-only checks:

```bash
# Talos side: confirm bond membership and which slave lacks carrier.
talosctl --nodes 192.168.42.56 --endpoints 192.168.42.56 read /proc/net/bonding/bond0
talosctl --nodes 192.168.42.56 --endpoints 192.168.42.56 get links | grep -E 'bond0|enp1s0f[01]'
talosctl --nodes 192.168.42.56 --endpoints 192.168.42.56 dmesg | grep -iE 'enp1s0f1|igb|ixgbe|i40e|link'

# Switch side: inspect the secondary k8s06 member, not only the LAG summary.
show lag k8s06
show interfaces brief ethernet 2/2/8
show interfaces ethernet 2/2/8
show logging | include 2/2/8
```

Approval-gated diagnostics workflow (for this issue and future recurrences):

1. Capture evidence first from Talos + Kubernetes + Ceph (commands above), then paste
   the outputs into the incident issue before taking manual action.
2. If the issue still has no clear root cause, request authorized operator approval to
   run switch-side deep diagnostics for **only** `k8s06` LAG and member port `2/2/8`.
3. Use time-bounded diagnostics (for example 10-15 minutes), then revert to baseline
   logging levels and keep all captured output in the issue for future comparison.

Temporary elevated diagnostics (requires explicit approval on core01):

- Increase logging only for the affected LAG/member path (`k8s06`, `2/2/8`) so we can
  capture LACP/member flaps, physical layer errors, and state transitions during the
  incident window.
- Collect at least three snapshots (`t0`, `t+5m`, `t+15m`) of:
    - `show lag k8s06`
    - `show interfaces brief ethernet 2/2/8`
    - `show interfaces ethernet 2/2/8`
    - `show logging | include 2/2/8`
- If no events appear even with temporary increased logging, treat that as evidence
  and prioritize host-side causes (NIC, PCIe seating/riser, firmware/driver, thermal).

Manual remediation path:

1. Verify Ceph is healthy before touching the host network path.
2. Reseat or replace the cable/transceiver between k8s06 `enp1s0f1` and core01
   `ethernet 2/2/8`.
3. If the link still has no carrier, move only that secondary leg to a
   known-good spare switch port and update the core01 LAG member mapping to the
   new port.
4. If the switch port comes up on another device but k8s06 still shows
   `enp1s0f1` down, schedule k8s06 maintenance for NIC/PCIe inspection or NIC
   replacement.
5. Confirm recovery with `/proc/net/bonding/bond0`: both slaves should report
   `MII Status: up`, and the Prometheus alert should clear after the rule's
   `for` interval.

### Private infrastructure UI authentication

Hubble, netboot.xyz, Prometheus, Alertmanager and VictoriaLogs use app-owned
Authentik proxy providers through the
[shared component](../kubernetes/components/authentik-proxy/README.md).
Provision and verify providers before switching the existing internal HTTPRoutes.
Do not add Authentik dependencies to core Cilium/monitoring/logging deployment
Kustomizations; optional UI identity Kustomizations depend on the application
operator separately.

The routes remain private. Backend HTTP ingress permits cluster Service clients;
it is not a replacement for their native authorization. Keep Prometheus and
Alertmanager reloader metrics on 8080 and Alertmanager peer traffic on TCP/UDP 9094. Netboot's separate UDP 69/TCP 80 boot service remains unauthenticated, with
`tftp-single-port` intact. VictoriaLogs TCP/UDP syslog remains on 5140 inside the
cluster, mapped from 514 by its dedicated LoadBalancer.

Chart-managed monitoring routes use narrowly targeted Helm post-renderers.
VictoriaLogs instead retains its app-owned protected route beside the native
backend; leave the stack's raw VLSingle route disabled. Re-render chart-managed
routes before an upgrade changes HTTPRoute names or rule layout. A route update must not change StatefulSet/PVC specifications or
restart Cilium agents. Verify backend readiness and real machine clients
separately from an anonymous SSO redirect. The read-only outside exposure job
checks public reachability with a positive control.

Autobrr instead uses its native OIDC client, not a proxy-auth bypass. Provision
the app-owned provider and both namespace-local ESO credentials first, then
enable the native client with the existing owner's immutable allowed subject.
Keep local password login enabled and automatic redirect disabled. Verify
discovery/PKCE, strict callback and state rejection, the unchanged original PVC,
and both visible login choices. The existing owner's ordinary browser
login/logout remains separate acceptance; do not generate an impersonated
token or reset the local account to manufacture it. See
[the authentication architecture](AUTH-ARCHITECTURE.md).

### Native VictoriaLogs storage and syslog

The [VictoriaMetrics application](../kubernetes/apps/observability/victoria-metrics/)
owns the VLSingle backend, `logs/` dashboard/UI resources, `logs-identity/`,
`collector/` and `logs-mcp/`. The retained `victoria-logs` HelmRelease uses native
dashboard-only mode: it preserves the generated dashboard model and runs no log
server. Keep the referenced GrafanaFolder and pinned logs datasource/plugin in
the owning instance.

The backend mounts the original 100Gi `server-volume-victoria-logs-0` claim at
`/storage` through the native `data` volume override. Explicit `storage: null`
removes the stack chart's generated-PVC default. Do not copy a Restore reference,
shrink the claim, reduce retention or change filesystem identity as a layout
refactor. The legacy headless `victoria-logs` Service remains the client endpoint;
keep its identity and the `victoria-logs` scrape job stable.

The dedicated `victoria-logs-syslog` Service retains VIP `192.168.69.125` and
TCP/UDP 514, forwarding to collector port 5140. Persistent collector queues and
Kubernetes checkpoints live at `/var/lib/vl-collector`. Keep that host path,
binary, tenant headers and remote-write URL stable; do not start a second queue
writer or restore the operator's broad `/var/lib` host mount.

Before a server handoff, verify healthy collectors, a ready same-volume CSI
checkpoint and a single writer. Stop the old writer before starting its
replacement, then verify buffered TCP/UDP probes, fixed historical queries,
scrape labels and application health. Retain recovery snapshots and old claims
until separately approved cleanup. For rollback, stop the native replica without
deleting its CR or owned legacy Service, and restore the original complete server
configuration; merely enabling the dashboard-only chart would use unsafe storage
and retention defaults.

### Internal metrics and log query router

The native `vmauth-victoria-metrics-internal:8427` Service routes
`/api/v1/targets` to vmagent, `/select/logsql/.*` to VLSingle and the remaining
metrics API paths to VMSingle. Keep that order: an explicit `targetRefs` list
replaces the chart-generated routes, including log routing. This is an internal
query router, not another SSO front door.

Radar discovers the native VMSingle query Service without a manual URL.
Keep VMAuth for the clients that need its combined query, targets and logs API.
Validate Radar with real PromQL results, not just a Ready Pod.

VMSingle can answer queries and metadata while reporting no scrape targets.
Before moving the Prometheus MCP URL or retiring its original source, verify
targets, metadata, range queries and historical acceptance separately; a healthy
`up` query alone does not certify the MCP contract.

The [metrics MCP delivery](../kubernetes/apps/observability/victoria-metrics/metrics-mcp/)
lives beside its owning application. Moving its Flux source/path must not
silently switch its backend before those acceptance checks.

Set notifier-only relabeling in `vmalert.additionalNotifierConfigs`. The chart
creates a configuration Secret and includes the Alertmanager target, so do not
add a duplicate target or combine this with notifier URLs or blackhole mode.
The legacy `prometheus` label is added only when absent. Global `external.label`
would also change recording-rule series. Native `vmalert -dryRun` validates
rules, not notifier configuration; test actual notification payloads with the
pinned binary and a loopback-only receiver, then check live delivery and
fingerprints. Keep the previous configuration mounted or available until the
new evaluator has delivered a live Watchdog update.

### Metrics exporter ownership and ingestion checks

The native stack owns the existing node-exporter and kube-state-metrics objects.
The source chart keeps `nodeExporter.forceDeployDashboards` enabled so changing
ownership does not remove its dashboard models. Verify source Helm inventory
removal before native adoption, then check all eleven resource UIDs, seven Pod
UIDs, selectors and metric labels. Do not blindly roll back to a source chart
revision that still owns those exporters.

`PrometheusIngestionStalled` and `PrometheusHeadStale` retain their alert identities
but use persisted `up` sample presence and timestamps on either metrics backend.
Fresh `up=0` samples prove working ingestion, not target health. Missing samples
must still alert when a read-only store serves queries; a successful health
endpoint or a missing ingestion-rate result is not proof of writable storage.
Run their loss, freshness and recovery cases with:

```bash
workdir="$(mktemp -d -t homeops-metrics-ingestion.XXXXXX)"
yq '.spec' kubernetes/apps/observability/kube-prometheus-stack/app/prometheusrule.yaml > "$workdir/metrics-ingestion.rules.yaml"
cp .github/tests/metrics-ingestion.test.yaml "$workdir/"
promtool test rules "$workdir/metrics-ingestion.test.yaml"
rm -- "$workdir/metrics-ingestion.rules.yaml" "$workdir/metrics-ingestion.test.yaml"
rmdir -- "$workdir"
```

### Rule and dashboard producer acceptance

Keep the stack's sync-job disabled until its generated manifests, not just its
Helm Job, pass complete rule/model and resource-identity checks. It fetches
upstream sources at execution time and can prune or attach owner references.
Use documented `OUTPUT` mode without cluster credentials and immutable local
source snapshots for inspection. Replacing the existing expressions, disabled
alerts or dashboard models is not a layout-only refactor.

The original control-plane ServiceMonitors use the legacy Prometheus service
account's token Secret. Preserve that account, Secret and RBAC, or verify a
replacement authentication path, before retiring their producer. Disabling the
whole chart is not safe while those monitors still depend on its credentials.
A retained chart may supply compatible templates without retaining a second
metrics runtime.

The retained release is a passive template/credential pack: the old operator,
exporters and Prometheus/Alertmanager CRs are excluded. For a runtime rollback,
restore only the operator and those two CRs while keeping native exporter
ownership. Their original claims use `Retain`; do not delete/recreate claims or
blindly restore a pre-handoff Helm revision.

### ToolHive CRD and operator ordering

The CRD and operator Kustomizations both wait for readiness, and the operator
HelmRelease depends on `toolhive-operator-crds`. Application alone is not CRD
Helm readiness. An OCIRepository's one-hour polling interval does not delay a
changed spec by one hour; shortening it is not a substitute for readiness.
For a grouped version upgrade, verify the actual new CRD chart is applied before
advancing the operator source, then verify generated workloads and normal MCP
clients. A dependency on Ready alone is not a strict chart-version lock.
Structural checks of current objects against proposed CRDs do not certify CEL,
authorization behavior or a successful controller rollout.
For a controlled grouped upgrade, hold the operator HelmRelease until the
new CRD Helm history version is applied and Ready, validate current objects
against the actual API server, then restore the hold's exact prior field
presence/value. Use the operational field manager and never leave an
unrecorded suspended reconciler after acceptance.

### Omada MCP v1 client migration

Use the in-cluster controller's MCP endpoint. It exposes Tier 1 read-only
tools with `OMADA_TOOLSETS=home`. Replace v0.15 operation IDs with the v1
intent tool names. The controller OAuth credentials are unchanged.
ToolHive declares `streamable-http`; pass Omada's native `--http` argument
because Omada rejects ToolHive's transport name in `MCP_TRANSPORT`.

Configure authorized clients at `https://mcp-omada-controller.homeops.ca/mcp`
with `Authorization: Bearer <token>` from `omada-controller-mcp-http-token`
in Azure Key Vault. Keep token values out of Git. The legacy connector for
the old controller is retired.
After rollout, verify `/health` still succeeds without credentials, `/mcp`
rejects unauthenticated requests, and authenticated `tools/list` shows only
Tier 1 tools. Verify a controller-backed read, not just a successful listing.

### Blackbox unprivileged ICMP

The LAN exporter permits `net.ipv4.ping_group_range = 1000 1000`, matching its
non-root group, while retaining RuntimeDefault seccomp and dropped capabilities.
Do not add `NET_RAW` or privileged mode for its ordinary IPv4 ICMP module.
This namespaced sysctl is for the normal Pod network, not `hostNetwork` or a
raw-socket `dont_fragment` configuration.

Validate a denied-group control and real loopback/node/device ICMP probes after
a security-default upgrade. Preserve the dedicated `zig01_probe` job: it gates
the Zigbee zeroscaler, and opening the single-client serial TCP endpoint can
evict Zigbee2MQTT. Token absence is safe for the current exporter-only Pod.
The proposed chart rejects simultaneous configReloader/configAutoReload; neither
is enabled here, so no extra sidecar or conflicting value is needed.

### LiteLLM image component upgrades

The 1.111 entrypoint preserves the monolithic proxy when its first argument is
a flag. The existing config/port/telemetry arguments therefore continue serving 4000. Ports 3000 and 4001 belong to explicitly selected UI/backend components;
image EXPOSE metadata alone is not permission to publish them.

Before a breaking image update, stage the exact digest against an isolated
database with no production credentials or external inference. Verify old-to-new
startup, native health/readiness, the managed virtual-key restrictions, allowed
model routing and denied anonymous/admin/unapproved requests. Local protocol
fixtures verify routing, not model quality or production MCP connectivity.
Retain the native database backup and test real approved clients after rollout.

### PrintGuard detector upgrades

The v3 detection model is a native persisted `settings.model` value:
`legacy`, `light` or `standard`. Do not invent a detection-model environment
variable or rewrite live state from an init container. Use the supported
settings interface for a reviewed change.

An allocated Intel device does not prove inference uses it. Check the native
runtime/device readout and model throughput on the actual node. A bounded
one-CPU, CPU-only full-HD synthetic check found Light had more frame headroom
than Standard for the active approximately 15 FPS camera; this is not an
accuracy evaluation. Choose the model deliberately before commissioning v3.
The deployed v3 selection is Light through the native `settings.update`
command, not a manifest environment variable. Its acknowledgement can precede
the buffered state-file write; verify completed persistence separately.
Preserve the current notification-only `on_defect: none`, threshold and cooldown;
do not turn on printer pause/cancel or MQTT control as upgrade acceptance.
Check actual plugin, Git and live Home Assistant consumers for removed
`margin`/`distances` fields; current v3 results use `defect_score`.

### NAS disk removal and cooling dependencies

For NAS disk maintenance, coordinate ZFS/SMART changes with the private SMFC
temperature inventory before handing back cooling. Its watchdog reads expected
disk counts from the same SMFC configuration and intentionally fails high on
incomplete telemetry. Follow the
[disk-change checklist](OOB-MANAGEMENT.md#disk-removal-and-replacement-checklist);
an exporter exclusion alone is not a complete hardware-change procedure.

### PrintStash browser capture

PrintStash uses a local 20 GiB Ceph PVC for SQLite, model files, thumbnails and
staging. A `Verified` storage-health response checks filesystem capabilities;
it does not prove the paired browser's upload/finalize workflow. The native
backup directory is on that same PVC, not independent disaster recovery.
Changing to Garage/S3 is a separate migration and is not required for capture.

The API uses the
[tested reusable recipe](https://github.com/osnabrugge/containers/tree/main/apps/printstash-api).
Kubernetes `fsGroup` can give private quarantine and native-import scratch
directories mode `2700`. The v0.16.0 image has a local patch for that case.
Upstream v0.18.0 restricts the mode to `0700` and refuses the operation if
it cannot do so, so its recipe no longer carries that patch.

Renovate first tracks the upstream API base in `osnabrugge/containers`.
The [image factory](https://github.com/osnabrugge/container-images/actions/workflows/printstash-api.yaml)
tests the merged recipe and checks for its matching frontend before publishing.
Home-ops Renovate tracks only the published API tag and digest; Flux derives
the frontend tag from the same pin. Keep the last matched pair if the build
fails or the new API is not published. Never merge a frontend-only update.

Check the [upstream upgrade guide](https://github.com/xiao-villamor/PrintStash/blob/v0.18.0/UPGRADE.md)
before merging a deployment update. The v0.16.0 to v0.18.0 upgrade applies the
v0.17.0 and v0.18.0 migrations, including DBOS 3.9.0. Verify a consistent
database/files/configuration backup and stop all old API and worker processes
before deploying; rollback requires restoring the backup, not just the old image.
PrintStash uses retry-only Helm upgrades to prevent an automatic image rollback.
The API command uses the native `app.db.migrate` module while preserving the
existing root-owned data and receipts; invoking the stock entrypoint would
change its runtime identity. No PVC replacement or ownership rewrite is part
of the upgrade. Do not clear ownership receipts or recursively remove staging
files to bypass a cleanup conflict.

The upstream local provider's deletion receipts include the Unix device number.
An RBD remap onto another node can change that number while preserving inode,
ctime and bytes. Reads/imports may still work, but old cleanup receipts can be
held as `storage_receipt_mismatch`. Preserve that fail-closed result; do not
rewrite device IDs or force deletion. Native ownership re-authorization or a
backed-up provider migration requires a separate reviewed recovery procedure.

For manual browser installs, use
[HomeOps capture fix 1](https://github.com/osnabrugge/container-images/releases/tag/printstash-extension-v0.15.1-homeops.1):
extension package **0.14.1**, built from server tag **v0.15.1**. The different
extension/server versions are intentional. Replace the existing unpacked
extension folder's contents and click **Reload** in the browser's extension
manager. Keeping the same folder retains its browser identity and pairing.
The package allows five minutes per file upload, while metadata operations
retain their ten-second deadline; cancellation and bounded cleanup remain active.
The release includes the AGPL license and modified-source archive.

If pairing is needed, open **Settings -> Imports -> Create pairing code** and
enter `https://printstash.homeops.ca` and that code in the extension. Codes are
single-use and expire after five minutes. Keep the extension popup open and the
source browser signed in. Completed captures appear in **Pending Imports** for
review and explicit import; discovery of file names is not a completed import.
Browser-device credentials are separate from human SSO and must not be replaced
by an authentication redirect on capture API routes.

Human login uses native Authentik OIDC, managed by the app-owned application
operator resource. The native blueprint owns only the app-specific role scope;
it does not change directory memberships. OIDC is additive: the existing local
administrator and its browser-device ownership remain intact as recovery, with
no email-based account linking. The current owner and existing administrator
group receive an app-only `printstash-admins` claim. Other users require a
reviewed entitlement and native collection/printer grants, not an administrator
shortcut. Verify a real human OIDC login and library access before considering
that login path commissioned.

After an API/extension update, verify an actual paired slot creation, byte upload,
finalization and native import, not just Pod readiness. Exercise a slow transfer
beyond the metadata deadline and a resolver scan while bytes are pending.
Recheck existing model downloads and the PVC identity. Retire the downstream
image/extension patches only after the replacement upstream release passes those
same behavioral and ownership-safety checks.

### Proxmox Datacenter Manager

PDM runs in its own `proxmox` namespace at `https://pdm.homeops.ca`, through
`envoy-internal` only. It is an optional management plane; neither Proxmox host
nor its guests depends on it to run. Retain direct host and out-of-band access.

The pinned LongQT-sea image contains PDM 1.1.9. Its default systemd entrypoint
is deliberately bypassed: Kubernetes starts the native privileged API as a
restartable init sidecar, configures it, then starts the web API as UID 33.
The Pod uses a native user namespace, no Kubernetes token, no host mounts or
host networking, read-only roots and RuntimeDefault seccomp. Only the mapped
root setup/helper receives CHOWN, DAC_OVERRIDE and FOWNER; neither daemon gets
SYS_ADMIN or NET_ADMIN. SSH/systemd are not started. Do not copy upstream's
unconfined Docker example into this deployment.
The two daemons share the Pod's process namespace, not the host's: their native
control sockets include the PID, so separate container PID namespaces would
make both PID 1 and cause an address collision.

Authentik supplies native OIDC, not an additional proxy login. Its app-owned
provider admits the existing owner and administrator group; PDM's separate ACL
grants only the declared administrator identity. Additional OIDC users do not
automatically receive a PDM role. The default realm is `authentik`.
`recovery@pdm` is an application-only recovery administrator, with its generated
password in Key Vault `proxmox-datacenter-manager` → `RECOVERY_PASSWORD`.
It is not a Linux/SSH or cross-platform automation account. Recovery state is
created only on a fresh volume; startup must not reset existing users, passwords
or MFA. Rotate a recovery password through PDM and the approved secret store
together. OIDC/remote drift fails bootstrap explicitly rather than overwriting
an existing integration.
Open the private PDM URL, keep the `authentik` realm selected, and choose
**Login (OpenID redirect)** for normal human sign-in. The local `pdm` realm is
for the separately stored recovery credential, not an alternative central
directory.

Remote enrollment uses pve01 and pve02's existing audit-only API tokens. Adding a
remote is not permission to create remote tokens, change host ACLs or enable
VM/network/storage writes. Validate its TLS certificate and real read-only API
access first; never compensate for a failed credential with root credentials.
The current policy permits only the declared Proxmox API endpoint, the private
OIDC endpoint and cluster DNS. Broaden both the reviewed bootstrap allowlist and
network policy deliberately when enrolling another remote.
Under an audit-only token, update-management queries can return
`403 /nodes/<node>, Sys.Modify`; this is an intentional permission boundary.
Do not grant host modification rights just to clear that panel or its log entry.

One retained Ceph PVC holds configuration, keys, native users, remote credentials,
state, RRD cache and logs. A memory-backed runtime directory is required for
PDM's shared configuration cache. Image upgrades occur through GitOps, not the
container's host-package-management UI. Host hardware/disk statistics and
systemd-dependent administration pages are not representative of the Proxmox
remotes when PDM itself runs in a container.

Hourly Kopiur backups stream `pdm.tar` from the mapped-root helper into the
existing encrypted repository; the mover remains non-root. Namespace-scoped
stream-exec opt-in and repository credentials are required. The tar contains
`config`, `state` and `cache`, not transient sockets or growing request logs.
Test extraction into a separate empty target first; never restore over live
PDM state. Validate native login, remote visibility, OIDC redirect/denial and
state/key identities after a rollout. Anonymous access to the realm list is
expected; protected APIs must reject anonymous requests.

### Descheduler storage-pod protection

The DefaultEvictor must retain system-critical and local-storage protections,
enable `PodsWithPVC`, and require `nodeFit`. Otherwise LowNodeUtilization can
evict a node-pinned Ceph OSD repeatedly; its replacement returns to the same
node and can preempt unrelated applications. PVC consumers such as Radar must
not be moved by automatic rebalancing. These protections do not disable normal
node maintenance or replace application disruption budgets.

For containment, record the existing reconciliation and replica settings before
suspending only the descheduler Kustomization and HelmRelease and scaling its
Deployment to zero. Validate the replacement policy using the exact deployed
image with `--dry-run=true`, `--leader-elect=false` and a single iteration before
restoring the recorded settings. Confirm protected workloads are rejected,
their Pod identities remain stable across a full descheduling interval, and
Ceph remains healthy. Do not clear RBD mappings or delete claims to compensate
for an eviction loop.

### NetBox shared media placement

The NetBox web and worker Deployments share one ReadWriteOnce media claim.
Worker affinity alone is insufficient: after the web pod is replaced, a
surviving worker can hold the claim on a different node from the replacement.
Both use Recreate strategy. The web pod has required affinity to its own
application name and instance, including workers; the worker retains its
required affinity to the web component. Including the web pod itself permits
Kubernetes's first-pod self-affinity exception when starting from zero pods.

Verify both consumers land on the same node, the original PVC/PV binding is
retained, and the web/API is usable. Do not delete the claim or force-detach it
to resolve this scheduling mistake.

### Authentik LDAP outpost assignment

An existing LDAP provider does not mean an LDAP outpost serves it. The panic
`no ldap provider defined` can occur when the outpost's provider list is empty.
The native LDAP blueprint owns the existing `ldap` outpost's assignment to
`Provider for LDAP`, preserving the existing outpost and provider identities.
Verify that assignment, pod readiness and the native LDAP listener separately.
This restores the internal outpost only; it does not provision LAN LDAPS access
or certify an appliance login, and changes no user memberships or MFA policy.

### NetBox Diode integration

Running Diode Pods are not proof that inventory is synchronizing. NetBox must
run an immutable image containing the compatible `netboxlabs-diode-netbox-plugin`
package, enable `netbox_diode_plugin`, and apply its migrations. Preserve the
existing NetBox version, credentials, database and media PVC during that change.
Build reusable images in the `containers` fork, not in this manifests repository.
Do not install a plugin into the live application virtualenv as a substitute for
a reproducible image.
The application image pins plugin 1.19.0 alongside its declared NetBox base. Its reusable
recipe and container tests live in the `containers` fork; the
`container-images` publication workflow builds that exact source revision.
The chart pins the published image digest, and plugin OAuth settings come from
the existing Key Vault data through a separate ExternalSecret.

Chart and custom-image updates are grouped by Renovate. Run
`python3 scripts/check_netbox_image.py` to verify the OCI chart appVersion against
the custom image's version/base labels and the standalone chart against the
operator chart's declared NetBox dependency range. This is a repository
coordination check, not an upstream API compatibility contract.

The check permits NetBox 4.7.8 on chart 8.5.0: the 8.5.1 chart package differs
only in `Chart.yaml`, and its OCI publication failed. The published image and
its immutable base must still match 4.7.8. The check reports this waiver on
stderr. Remove the exception when updating the chart.

The existing flate image-extraction job already renders the chart with repository
values; a successful render does not imply the pinned application moved to the
chart's newer default image. Verify both.

The tested publisher change tracks one immutable upstream NetBox base, derives
its published version, checks the native release and preserves packages already
provided by that base. The addon-only hashed lock plus `uv pip check` must fail
instead of downgrading a newer upstream dependency. Recipe/publisher publication
is still owner-gated; the tested 4.7.6 candidate is not a deployed release until
its approved recipe commit, publisher checkout pin and image digest are landed.

The Diode Auth initializer creates absent Hydra clients from the existing
ExternalSecret and verifies a real token with the exact role-specific scopes.
It does not overwrite existing client settings or rotate a mismatched secret.
Unexpected scopes, credentials or transport failures keep initialization failed
instead of silently widening access.
Hydra must use `STRATEGIES_JWT_SCOPE_CLAIM=string`: `list` emits an `scp` array,
but the released Diode authorizer requires a `scope` string. Bootstrap checks
that JWT representation as well as the token response. After changing it,
restart the stateless reconciler once to discard a cached incompatible token.
Hydra's administrative port is restricted to Diode Auth's Pod, including its
initializer. The reconciler can use only the public token port; unrelated Pods
must not be able to create or reset OAuth clients through Hydra's admin API.
This cluster requires explicit service-return ingress rules for approved DNS
and PostgreSQL peers in the client port range, as used by LiteLLM. These are
bounded transport exceptions, not an upstream Cilium repair or permission for
those peers to access Hydra's administrative port.

**Cilium same-node Service fault:** The LAN blackbox exporter must remain off
the Prometheus node while
[cilium/cilium#47913](https://github.com/cilium/cilium/issues/47913) is unresolved.
Its required hostname anti-affinity makes the earlier stateless reschedule
durable; this is containment, not a repaired upstream datapath. The Kritika
merge guard likewise must not share a host with `observability/gatus-sidecar`.
On the Gatus node, credential-free guard-policy probes reached the Pod IP but
timed out through its Service VIP; the same probes reached both paths from
another node. The guard therefore uses required cross-namespace hostname
anti-affinity for Gatus, without widening policy or bypassing its health gate.
Keep netkit,
endpoint routes and `socketLB.hostNamespaceOnly: true` unchanged. A local
HTTP/ingress canary passed with full pod socket LB, but the global change lost
Ceph monitor quorum and was rolled back; all three monitors and clean PGs
recovered without a storage reset. The route-only alternative did not repair
the existing Service path and was also reverted. Do not repeat either
experiment globally, widen client ephemeral ingress, use an unqualified image,
or migrate all workload networking without a representative storage/network
qualification plan.

The reconciler uses NetBox's `/api/plugins/diode` endpoint. The NetBox plugin and
discovery agents also need a front door serving both prefixed Diode gRPC methods
and `/diode/auth` HTTP endpoints on the same authority, with authentication on
gRPC requests and no unauthenticated direct-backend bypass. The internal
`netbox-diode:8080` gateway provides this contract; it has no public HTTPRoute.
Backend policy permits raw gRPC only from that gateway. Keep the Diode service
account non-superuser and retain normal NetBox change logging.

The rootless Orb agent currently polls only `pdu01`, `pdu02`, `ups01` and
`ups02` every five minutes using the existing read-only SNMP credential.
Each target declares its existing NetBox primary key; names are not discovered
or renamed. Only device facts are ingested: their platform and SNMP system
description, with the existing site, role and device type explicitly preserved.
Rack placement, addresses, cabling, custom fields and comments are not emitted.
These devices return ambiguous or non-printable interface names, so their
interface proposals are disabled rather than creating duplicate or invalid
interfaces. This is not fleet-wide hardware, port or cable discovery.

The SNMP credential comes from the AKV `netbox-discovery-snmp` object through
the app-owned ExternalSecret of the same name; it is not embedded in the agent
ConfigMap. Restore Azure access rather than generating a replacement credential.
The ConfigMap disables
Flux substitution so Orb resolves credential environment variables at runtime.
The agent has no Kubernetes API token and egress is limited to the four SNMP
endpoints, cluster DNS and the authenticated gateway.

Commission discovery only after a real authenticated ingestion reconciles a
known live fact onto the intended existing NetBox object and a repeat run is
idempotent. Start with explicit targets and matching IDs; preserve manual names,
rack assignments, cabling and fields the collector cannot actually discover.
An OAuth token or Ready HelmRelease alone is not end-to-end verification.
Verify both real scheduled ingestion and its applied NetBox changes, followed
by a repeat cycle without duplicate objects or repeated data changes. Retain
the manual-field baseline during commissioning. Negative controls must reject
bad secrets, forged JWTs, valid tokens lacking ingestion scope and direct
connections to the raw ingester or Hydra admin API. Redact runtime credentials
when examining agent logs.

#### Discovery operations and enrollment

The four enrolled devices reconcile automatically; there is no manual action
per polling cycle or per observed field change. Diode is ingestion plumbing;
Orb performs discovery. The installed plugin's **Diode** menu contains
**Settings** and **Client Credentials**, not a commissioned discovery dashboard
or an approval queue.

Check scheduled collection with the repository kubeconfig:

```sh
kubectl -n observability logs deployment/netbox-diode-discovery --since=15m
```

Look for `SNMP crawl complete` and `entities ingested successfully` for each
target. Those establish collection/submission, not applied changes by themselves:
check the reconciler for errors and the intended NetBox device's change log
when a discovered fact changes. Repeated identical data is deduplicated and need
not produce a new NetBox change record. Pod readiness alone is not freshness.

To enroll another existing device under the current policy:

1. Confirm its existing NetBox ID, live management endpoint, supported collector
   and approved read-only credentials.
2. Inspect a separate collector's dry-run payload first. Orb supports
   `orb.backends.common.diode.dry_run: true` with
   `dry_run_output_dir: /opt/orb`; use disposable scratch storage, not a change
   that stops the production collector from ingesting.
3. Add the reviewed target/ID and preserved type/role defaults to
   `kubernetes/apps/observability/netbox-diode/app/agent.yaml`. Extend both SNMP
   peer lists in the adjacent `discovery-networkpolicy.yaml`; otherwise the
   collector cannot reach the new device. Keep credentials in approved secret
   storage, not the ConfigMap.
4. Build the `netbox-diode` Flux Kustomization, commit/push and request
   reconciliation. Reloader rolls discovery when its generated ConfigMap changes;
   verify that rollout and two scheduled cycles, correct object matching,
   unchanged manual fields and repeat-run idempotency.

Automatic address discovery is supported by the deployed Orb version:
`scope.targets[].host` accepts a CIDR or IP range. It is not enabled here.
Crucially, `netbox_id` is ignored for range targets, so replacing the explicit
list with a subnet does not preserve this policy's exact-ID matching guarantee.
SNMPv2c range probes also send the community to every scanned address; prefer
SNMPv3 for scanning outside a trusted scope.

For less manual enrollment, an inventory-to-policy generator can select approved,
tagged NetBox devices and emit exact IDs/endpoints. That generator is not deployed.
Orb's supported local/Git config managers do not themselves query NetBox for
targets. Git-managed policies can refresh separately, but initial backend and
config-manager settings still require a restart. Choose an explicit discovery
scope and matching policy before enabling broad automatic ingestion.

### Radar ingress hostname and authentication

Radar now uses the app-owned Authentik proxy application and native proxy-mode
authentication. The internal HTTPRoute sends traffic to Authentik; a NetworkPolicy
allows only the outpost and Prometheus to reach Radar's backend. Only
`/api/health` is anonymous.

Radar's unauthenticated shared listener checks the request hostname. Its
`allowedHosts` Helm value is a list of hostnames, not client IP ranges:

```yaml
allowedHosts:
    - radar.homeops.ca
```

The HTTPRoute is managed separately from Radar's chart, so the chart cannot
automatically add that route's hostname. Keep this route on `envoy-internal`.
Commit and push the HelmRelease before requesting Flux reconciliation; local
commits and working-tree edits are not deployment sources.

After reconciliation, verify both the UI and a fresh MCP initialization. A
client that cached the earlier initialization failure may need reconnecting.
The hostname allow-list is not authentication.

The operator-managed application admits the existing `authentik Admins` group,
explicitly approved application users, and the native `radar-mcp` service principal. Radar reads the username from
`X-Authentik-Username` and the app-scoped role from `X-Authentik-Meta-App`.
Using the app slug avoids treating Authentik's pipe-separated directory groups
as Radar's comma-separated group list. The corresponding Kubernetes group is
`radar`, bound to workload operations and read-only views, not `cluster-admin`.
It can restart/scale workloads and manage Jobs, but cannot delete PVCs or write
RBAC. `trustedOrigins` retains browser-origin validation through the proxy.
The owner-approved `radar-read-secrets` binding also grants the group
`get/list/watch` on Secrets for Helm release history. Kubernetes RBAC cannot
filter Secret lists by Helm's type or labels: this includes other Secrets
cluster-wide, not just release records. Keep application admission restricted;
this grant does not include Secret writes, RBAC changes or PVC deletion.

The separate `radar-read-kopiur` role grants only `get/list/watch` on Kopiur
ClusterRepositories, Snapshots, SnapshotPolicies and SnapshotSchedules to both
the `radar` group and the backend `observability/radar` ServiceAccount. Check both
identities when diagnosing a forbidden read. The CNPG workspace reads its own
CRDs and Barman ObjectStores without granting PostgreSQL or backup operations.

Upgrade Impact checks use the signed-in identity. The `radar` group can list
IngressClasses, FlowSchemas and PriorityLevelConfigurations and get the exact
API server `/metrics` URL. Do not add `nodes/proxy` to this shared group: it
cannot be limited to `/metrics` and allows access to other kubelet endpoints.
Verify kubelet runtime evidence separately with the operator identity. No
kube-proxy DaemonSet is expected with Cilium's kube-proxy replacement enabled;
verify Cilium status rather than installing kube-proxy to satisfy the check.

Radar reads Trivy Operator's `VulnerabilityReport` resources. The Trivy chart
aggregates report reads into Kubernetes `view`, which Radar already uses. It
scans images across namespaces, with two concurrent jobs and no cluster-wide
registry credential access. Reports arrive as each scan completes; a missing
report does not mean an image is clean. Findings are advisory, not an admission
policy.
The chart's `500M` default killed scans of the Kritika runner image. Scan
containers request `512Mi` and are capped at `1Gi`; keep the two-job bound in
place when changing scan resources.

Grant application access in that application's `AuthentikApplication`
`spec.access.rules`, referencing an existing user or a dedicated non-superuser
group. Commit and reconcile the identity Kustomization, then verify the actual
policy result for the intended user. Do not add a user to `authentik Admins`
merely to expose an application: directory administrator status is a separate
privilege. UI-only bindings on operator-managed applications can be reconciled
away. Each application's admission policy is independent of its backend role
mapping, and successful policy evaluation is not proof of a human browser login.

The machine principal has no Authentik groups, roles or administrative API
credential. Its app password and Radar's persistent cookie-signing secret are
stored in Key Vault `radar-auth`; ESO delivers only the signing key to Radar.
MCP clients use the outpost's supported HTTP Basic app-password authentication,
not an Authentik API token or anonymous alternate route. Keep the header only in
private, ignored client configuration; never commit it. Reconnect the MCP
client after changing its authentication configuration.

For validation, use a disposable Deployment: perform the restart through the
authenticated Radar API/MCP, verify the restart annotation and Ready replica,
then remove only that fixture. Also verify anonymous MCP/API requests redirect
to authentication, invalid credentials fail, and an untrusted pod cannot reach
the backend with forged identity headers.

### Cluster resource policy audit

Scheduling uses resource **requests**, not current usage. Compare the allocated
requests in `kubectl describe node <name>` with `kubectl top node <name>`.
A node can have idle CPU and free memory but insufficient unreserved CPU for
another pod. Check the requested resource and workload placement before
reducing requests or moving stateful Ceph workloads.

CephFS controller placement is configured through the CSI Driver's supported
node-affinity values, not by patching its generated Deployments. Prefer workers
while retaining both replicas, hostname anti-affinity and existing resource
requests. Verify actual placement and scheduling headroom after reconciliation.

Use this to find containers missing CPU/memory requests/limits:

```bash
# Count missing by namespace
kubectl get pods -A -o json \
  | jq -r '.items[] as $p | ($p.spec.containers // [])[] as $c |
      select(($c.resources.requests.cpu // "")=="" or ($c.resources.requests.memory // "")=="" or ($c.resources.limits.cpu // "")=="" or ($c.resources.limits.memory // "")=="") |
      $p.metadata.namespace' \
  | sort | uniq -c | sort -nr

# Sample offenders
kubectl get pods -A -o json \
  | jq -r '.items[] as $p | ($p.spec.containers // [])[] as $c |
      select(($c.resources.requests.cpu // "")=="" or ($c.resources.requests.memory // "")=="" or ($c.resources.limits.cpu // "")=="" or ($c.resources.limits.memory // "")=="") |
      [$p.metadata.namespace, $p.metadata.name, $c.name] | @tsv' | head -80
```

### Download retention and seeding recovery

Arr import completion and tracker seeding completion are different lifecycles.
Completed torrents can correctly disappear from an Arr queue while still
needing to seed. Cross-seeds can share one physical download path, so deleting
one torrent's files can break another torrent's tracker obligations.

Radarr, Sonarr and Lidarr therefore leave completed torrents in qBittorrent;
`removeCompletedDownloads` is disabled. Cleanrr's `remove_from_client` remains
false. Do not enable file cleanup merely because an Arr queue is empty.
TorrentDay retains its configured seed-time target without a ratio-only early
stop. Agregarr syncs only the owner's configured watchlist, not other users'
watchlists.

The unmanaged legacy Radarr `Any` profile does not automatically upgrade
existing files. Movie monitoring, missing-movie intake and the Recyclarr-managed
quality profiles retain their existing behavior. Recovered torrents are held for
reseeding instead of trusting historical local seed counters while tracker
obligations are being checked.

Recover missing payloads only from recorded import paths with matching file
sizes. Create non-overwriting hardlinks on the existing data filesystem; never
silently fall back to copying, moving, deleting, or redownloading media. Stop
only the already-broken torrent, force a hash check, and resume only after the
entire torrent verifies complete. Incomplete or unavailable data stays stopped
for an explicit recovery decision. qBittorrent 5.3 share-limit API calls require
both `shareLimitAction` and `shareLimitsMode` as well as the numeric limits.

---

## Post-bootstrap: GitOps restoration

The native full bootstrap already includes CNI and the critical-path charts.
Do not rerun bootstrap just because a later application is waiting for storage,
secrets or a recovery decision.

### Phase 1: Platform foundation (automatic via bootstrap helmfile)

The `mise run //bootstrap:cluster` workflow reaches the Helmfile apps stage after
the node, Kubernetes, direct kubeconfig and base-manifest stages. It installs:

1. **Cilium** (CNI + BGP + LoadBalancer) — nodes become Ready
2. **CoreDNS** — cluster DNS
3. **Spegel** — registry mirror
4. **Cert-Manager** — TLS certificate issuance
5. **External-Secrets + AzureKV** — ClusterSecretStore for all app secrets
6. **Flux Operator + Flux Instance** — GitOps controller watching this repo

**Checkpoint:** After this completes, Flux begins reconciling `kubernetes/apps/` automatically.

### Phase 2: Platform services (Flux-managed, auto-reconcile)

Flux then reconciles the remaining platform services. Readiness depends on
their actual dependencies and retained data, not a fixed recovery deadline:

- **Rook-Ceph** — Distributed storage (OSD formation takes ~5-10 min)
- **OpenEBS LocalPV** — Local hostpath storage
- **Envoy Gateway** — Ingress (internal + external gateways)
- **Cloudflare Tunnel** — External access via `*.homeops.ca`
- **Metrics Server, Snapshot Controller** — Cluster services
- **Kube-Prometheus-Stack** — Monitoring

**Checkpoint:** `kubectl get cephcluster -n rook-ceph` → HEALTH_OK (takes time)

### Phase 3: Applications (Flux-managed, auto-reconcile)

Applications across the namespace indexes can reconcile once their declared
storage and secrets dependencies are ready. Verify each application's existing
PVC, backup backend and restoration requirements; a healthy HelmRelease does
not prove its data is restored.

Use the [backup/recovery contract](BACKUPS.md) and the owning app's actual
Kopiur/legacy resources. Triggering a snapshot creates a backup, not a restore.
Do not delete/recreate a PVC or force a stateful release to satisfy a dependency
gate. Database recovery and applications retaining legacy volume ownership
require their own approved recovery plans.

### Known blockers to verify before bootstrap

1. **Brocade BGP:** Cilium peers with `192.168.42.4` (ASN 64513). Verify BGP daemon is running with neighbors for `.42.51-.56`. Without this, LoadBalancer IPs (192.168.69.0/24) won't be reachable.
2. **Storage/backup availability:** Verify NAS02 for its existing NFS consumers and NAS01 Garage for Kopiur's object store, plus the relevant database backups. Do not infer one backend's health from the other.
3. **AKV secrets:** All ExternalSecrets depend on the `azurekv` ClusterSecretStore. Verify AKV credentials haven't expired.
4. **Cloudflare Tunnel:** Check tunnel status in Cloudflare dashboard — auth tokens in AKV may need refresh.

### NAS01 SMART exporter recovery

The host-owned source is `/mnt/local/docker-compose.yml` on NAS01. Edit only
the `smartctl-exporter` service and validate Compose before recreating that
service with `docker compose up -d --no-deps smartctl-exporter`; do not restart
Garage or change pool/disk configuration for an exporter problem.

- Use verified `/dev/disk/by-id` paths with the actual `scsi`, `sat` or `nvme`
  type and the read-only identity-directory mount. Linux `sdX` enumeration is not
  a durable device identity; update the explicit list when replacing hardware.
- The zero-capacity UDISK USB device that appeared as `/dev/sdr` has no supported
  SMART interface and must not be forced into the monitored disk list.
- Version 0.15.0 has a reproduced missing-SAS-descriptor regression:
  [prometheus-community/smartctl_exporter#403](https://github.com/prometheus-community/smartctl_exporter/issues/403),
  with [prometheus-community/smartctl_exporter#397](https://github.com/prometheus-community/smartctl_exporter/pull/397)
  still unmerged at the repair. NAS01 is pinned to official
  `quay.io/prometheuscommunity/smartctl-exporter:v0.14.0` digest
  `sha256:cfe22c36d7d2fac48ebf619707305acb65eb0fb670656eb80f356e606d782bc1`.
  This is a rollback mitigation, not a claim that the upstream bug is fixed.
- After reseating the 8 TB member, the supported inventory is
  35 physical disks: four SAS, twenty-three SATA and eight NVMe.
  The previously unmonitored SATADOM remains omitted: its duplicate ATA
  attribute ID 1 causes duplicate Prometheus samples. A native SMART read
  passes health but reports an unsupported-command bit; do not call it a
  failed disk or claim complete SATADOM telemetry.
- Downgrading alone is insufficient if the SATADOM is included: both versions
  reject its duplicate samples. Changing between `sdX` and stable IDs cannot
  fix either upstream metrics bug.
- Verify `/metrics` returns HTTP 200 after a full five-minute repoll,
  `smartctl_devices` is 35 and the Prometheus target is up. That counter is
  configured inventory, not proof of 35 fresh SMART reads. The default
  `--smartctl.powermode-check=standby` skips sleeping disks; verify missing
  readings with the same `smartctl --nocheck=standby` command and require actual
  standby messages rather than assuming an open failure is harmless.
  Active devices must expose their expected health series. Preserve disk
  spindown; do not silently change the check to `never` just to fill the metrics
  cache. Preserve real historical-error bitmasks and failing-disk alerts.
- Original Compose rollback copies are retained beside the host source.
  Confirm other container identities and `zpool status -x` are unchanged.

Overall SMART `PASSED` does not mean every sector is readable.
`SmartDevicePendingSectors` warns when raw ATA attribute 197 remains above
zero for five minutes, independently of the overall health bit. Normalized
attribute values and historical reallocation counts do not trigger this rule.
Correlate the stable disk identity, raw pending/offline-uncorrectable counts
and native pool errors. A corrected ZFS read with no known data errors proves
that redundancy repaired that read, not that the disk is reliable again.
Do not clear evidence, write-zero a drive or start overlapping stress tests
to make the warning disappear.

The focused regression uses the same native `promtool` rule evaluator as
Prometheus. From the repository root, with `yq` and `promtool` available:

```bash
workdir="$(mktemp -d -t homeops-smartctl.XXXXXX)"
yq '.spec' kubernetes/apps/observability/smartctl-exporter/app/prometheusrule.yaml > "$workdir/smartctl-rules.yaml"
cp .github/tests/smartctl-pending-sectors.test.yaml "$workdir/"
promtool test rules "$workdir/smartctl-pending-sectors.test.yaml"
rm -- "$workdir/smartctl-rules.yaml" "$workdir/smartctl-pending-sectors.test.yaml"
rmdir -- "$workdir"
```

### NAS01 stalled shutdown and self-test reporter

- PiKVM **Shortcuts -> Alt+SysRq** provides kernel recovery independent of
  systemd. `S` attempts sync and `U` attempts read-only remount; wait for actual
  completion messages. `B` is an emergency reboot without an implicit flush,
  not a guaranteed clean shutdown. Verify the selected NAS channel, emergency
  reset approval, new boot ID, native jobs and pool state. Do not blindly use
  every REISUB key: the configured bitmask may allow only some operations.
- [nas01_smart_report.py](../scripts/nas01_smart_report.py) is the source for
  `/mnt/local/scripts/smart-report.py`, called by the existing native cron task.
  It discovers every nonzero-capacity rotational `sd*` disk through sysfs and
  opens stable whole-disk `by-id` paths with automatic SAS/SATA detection.
  It reads existing self-test logs; it never starts tests or changes disks.
- Preserve the original 180-second read budget: a healthy drive's native
  command timeout can be 60 seconds. After a read timeout, kill/reap has a
  separate three-second bound and no further devices are probed in that run.
  The inherited lock and bounded kill/reap prevent a stuck SMART child from
  wedging the reporter or causing subsequent invocations to launch more probes.
  They do not repair uninterruptible kernel I/O or a failing controller.
- `nas01_smart_selftest_probe_success` covers every discovered HDD.
  `nas01_smart_selftest_available=0` means no completed stored test, not a
  fabricated pass. Aborted, reset-interrupted or in-progress entries are skipped
  in favor of the most recent completed test, preserving a preceding failure.
  On collection failure the script exits nonzero, reports failure explicitly,
  and retains the previous failed-test/age snapshot and timestamp. The timestamp
  advances only after a complete successful collection; collection and hardware
  failures have separate alerts.
- Before updating the host, retain a protected exact-source rollback copy,
  preserve owner/mode and the existing cron command, and validate:
  `python3 -m unittest discover -s scripts -p test_nas01_smart_report.py`.
  Check native cron completion and actual per-disk Prometheus coverage after
  deployment. Never dismiss real disk failures just to make monitoring green.

### Unpackerr v1 insights and recovery

- The internal-only `unpackerr.homeops.ca` route goes to Authentik's embedded
  proxy, not directly to Unpackerr. Its app-owned
  [identity declaration](../kubernetes/apps/default/unpackerr/identity/application.yaml)
  permits the existing `authentik Admins` group. No local UI password or new
  interactive agent account is provisioned.
- The UI role is limited to queue, history, logs, statistics and system
  information. Queue mutations and configuration writes are denied; existing
  Starr settings and API keys remain GitOps/External Secrets owned.
- The [network policy](../kubernetes/apps/default/unpackerr/app/networkpolicy.yaml)
  allows backend ingress only from Authentik server pods and Prometheus. A
  spoofed identity header from another pod must not reach the application.
  Keep the trusted-proxy settings and policy together.
- Port 5656 serves the UI/API/WebSocket and authenticated metrics. Prometheus
  uses a separate `system:metrics:read` key from the `unpackerr` Key Vault
  secret, through External Secrets; that key cannot access the UI API.
- The `unpackerr` PVC stores `/config`, logs and JSONL history and is backed up
  by Kopiur. The NFS downloads mount is unchanged. Keep a single extractor:
  the workload uses `Recreate`, not overlapping rolling-update workers.
  Settings remain environment/External Secrets owned; an optional TOML file is
  not required in this mode. JSONL history is created when extraction events
  occur, not merely because an idle process starts.
- Before a future major update, use an isolated synthetic archive with no
  production Starr credentials or writable downloads. Verify authentication,
  rejected writes, metrics, WebSocket updates and history across restart.
  The v1 extractor intentionally changes the default Starr expansion-ratio cap
  from 5:1 to 7.5:1; do not claim identical extraction behavior or invent an
  unsupported setting to hide that change.
- Rollback requires quiescing the extractor, pinning the prior image, disabling
  its new web exposure as appropriate, and preserving the PVC/history and
  source downloads. Do not delete the PVC or use a force Helm upgrade to
  recover a configuration problem.

---

## Torrent port-forward configuration

qBittorrent uses a dedicated LoadBalancer IP (`192.168.69.123`) on port `31288` for inbound BitTorrent peer connections. This is separate from the web UI (which goes through envoy-internal at `192.168.69.121`).

### Firewall port-forward on fw01 (OPNsense)

The firewall NAT rule must forward WAN:31288 → `192.168.69.123:31288`.
The alias that backs the destination (e.g., `torrent_hosts`) **must contain only the direct IP** — never the hostname `qbittorrent.homeops.ca`.

**Why:** `qbittorrent.homeops.ca` resolves to `192.168.69.121` (envoy-internal) via unbound DNS override.
If the hostname is in the alias alongside the direct IP, OPNsense creates a round-robin table entry and 50% of inbound torrent connections will be forwarded to the wrong IP, silently breaking peering with private trackers and causing ratio degradation.

**Correct alias config (torrent_hosts):**

```
192.168.69.123    ← direct LB IP only
```

**Verify port-forward is working:**

```bash
# From fw01: confirm pf state table shows ESTABLISHED connections on :31288
pfctl -ss | grep 31288

# From a LAN host: confirm the port is reachable
nc -zv 192.168.69.123 31288

# From Gatus: the "qBittorrent BitTorrent Port" service endpoint should show success
# at https://status.homeops.ca
```

### Monitoring

After a rebuild, verify:

- Gatus endpoint `services / qBittorrent BitTorrent Port` → green (TCP 192.168.69.123:31288)
- Prometheus alert `QBittorrentUploadStalled` is NOT firing (upload > 1 KB/s when seeders > 10)
- Reannounce all torrents to trackers after any port-forward disruption:
    - qBittorrent → select all → right-click → Force Reannounce
    - or via API: `curl -X POST 'http://qbittorrent.homeops.ca/api/v2/torrents/reannounce?hashes=all'`
