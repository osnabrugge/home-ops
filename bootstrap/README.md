# Bootstrap

This directory brings newly installed or deliberately rebuilt Talos nodes under
Flux management. It is not an upgrade or refactoring procedure for the running
cluster. Read the [rebuild runbook](../docs/REBUILD-RUNBOOK.md) before using it.

Mise registers the bootstrap, infrastructure, Kubernetes and Talos task groups.
List all groups with `mise tasks ls --all`; root helper tasks are hidden.
Task discovery and Helmfile rendering do not commission a rebuild: verify
secret availability and Talos schema compatibility before applying anything.

## Prerequisites

- Install `mise`, `az`, `talosctl`, `minijinja-cli`, `yq`, `jq`, `kubectl`,
  `helm`, `helmfile`, `kustomize`, `gum` and `curl`.
- Sign in with `az login` and select the intended subscription.
- Review and trust the repository's Mise configuration, then run `mise install`.
  The root configuration supplies the `template`/`log` tasks and inherited
  `node` completion template. Validate each group with
  `mise -C bootstrap tasks validate` (substitute `talos`, `kubernetes` or
  `infrastructure` for the other groups).
- Keep valid `talosconfig` and `kubeconfig` files in the repository root.
  The root [Mise configuration](../.mise/config.toml) sets `TALOSCONFIG` and
  `KUBECONFIG` to these paths.
- Verify direct connectivity to each node and the existing IPv4 BGP/DNS setup.
  Bootstrap does not configure the switch or firewall.
- Verify recoverable application and database backups, including access to the
  original encryption passwords and storage credentials.

### Azure secrets

| Key Vault object in `keyvault-kube` | Required content                                                         |
| ----------------------------------- | ------------------------------------------------------------------------ |
| `talos-secrets`                     | The original native Talos YAML secrets bundle for this cluster           |
| `azurekv`                           | JSON with `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`    |
| `cloudflare`                        | JSON with `CLOUDFLARE_TUNNEL_ID`                                         |
| `network-ups-tools`                 | JSON containing `UPSMON_PASSWORD`; preserve the existing SNMP properties |

`talos:secrets` reads `talos-secrets` using `az keyvault secret show`. The native
bundle is different from the legacy flat JSON object named `talos`. Import the
original bundle unchanged when migrating an existing cluster; do not generate
new cluster credentials merely to change secret providers.
When importing from the legacy object, reshape its fourteen values into the
native `cluster`, `secrets`, `trustdinfo` and `certs` fields without changing
them. Validate the bundle with `talosctl gen config --with-secrets`, compare
every imported value with the original, and keep the legacy object intact.

`bootstrap:gen-secrets` deliberately generates and replaces `talos-secrets`.
Its confirmation warns that the result no longer matches the running cluster.
Use it only for an intentional new cluster identity, not routine migration.
The task sends the value through stdin and suppresses Azure's response.

The bootstrap manifests retain `azkv://...#KEY` placeholders. The root
`template` task calls [akv-inject.sh](../scripts/akv-inject.sh), not
`az keyvault secret set`, after Jinja rendering and before `kubectl apply`.
Neither 1Password nor
`op inject` is needed. Rendered Secrets and machine configurations are sensitive;
do not commit them or attach their output to logs or reviews.

## Network prerequisites

The source declarations are in Cilium's
[networking.yaml](../kubernetes/apps/kube-system/cilium/app/networking.yaml).

| Item                           | Declared value                                   |
| ------------------------------ | ------------------------------------------------ |
| Core switch BGP peer           | `core01`, `192.168.42.4`, ASN `64513`            |
| Cilium BGP ASN                 | `64514`                                          |
| Control planes                 | `k8s01`–`k8s03`, `192.168.42.51`–`192.168.42.53` |
| Workers                        | `k8s04`–`k8s06`, `192.168.42.54`–`192.168.42.56` |
| LoadBalancer pool              | `192.168.69.0/24`                                |
| Kubernetes API VIP             | `192.168.69.120:6443`                            |
| Envoy internal / external VIPs | `192.168.69.121` / `192.168.69.126`              |

The running kubeconfig uses `https://k8s.in.homeops.ca:6443`. Before a rebuild,
align that name across DNS, the API Service annotation, the Talos cluster
endpoint, certificate SANs and the generated kubeconfig. The copied
`k8s.internal` endpoint is not an environment default.

The API Service uses `externalTrafficPolicy: Local`: an API route must lead to a
node with a local apiserver. Six BGP peers do not mean six API backends. Before
Cilium is available, use a control-plane address such as
`https://192.168.42.51:6443`, not a worker or the VIP. All six nodes have their
own Talos API on port 50000; that is separate from the Kubernetes API.

Read-only checks on the Brocade switch:

```text
show ip bgp summary
show ip route
show ip bgp 192.168.69.120
```

Check established peers and installed API routes. Certificate SANs do not
identify which backend served a request and cannot demonstrate ECMP balancing.
Switch/firewall changes require separate approval and a tested rollback; do not
replace the running BGP configuration with an example from another cluster.

### DNS and HTTP/3

LAN DNS is provided through the OPNsense environment, not a UniFi UDM.
Envoy's [configuration](../kubernetes/apps/network/envoy-gateway/app/envoy.yaml)
enables HTTP/3. DNS HTTPS records can advertise `alpn="h3,h2"`, but this
advertisement does not prove that UDP 443, TLS or HTTP/3 works.

For a record that has actually been configured on gw01's dnsmasq:

```sh
dig +short @192.168.42.1 internal.homeops.ca HTTPS
```

Verify HTTP/3 separately with an HTTP/3-capable client against an appropriate
application hostname. A public Cloudflare edge response does not prove that the
client reached Envoy over QUIC. LAN and public DNS/exposure are separate tests.

## Bootstrap stages

Once all prerequisites and non-destructive validation pass:

```sh
mise run //bootstrap:cluster
```

The order in [mise.toml](mise.toml) is:

```text
nodes -> k8s -> kubeconfig --direct -> base -> apps -> kubeconfig
```

1. **nodes:** Render and apply every declared control-plane and worker template,
   using `--insecure` for unconfigured nodes. This inventory does not depend on
   the client configuration's default node selection. A matching
   certificate-required error is treated as an already-configured node, not an
   instruction to reset it; other errors stop bootstrap.
2. **k8s:** Bootstrap the first control-plane endpoint. Success and
   `AlreadyExists` complete this stage; other errors stop bootstrap explicitly.
3. **kubeconfig --direct:** Fetch credentials and select a direct control-plane
   endpoint while the Cilium VIP is unavailable.
4. **base:** Wait for `/readyz` on the configured control-plane endpoints, then
   registration of every declared node. These waits have bounded timeouts and
   do not require workers to serve port 6443 or nodes to be CNI-ready. Resolve
   the Azure placeholders, then apply bootstrap namespaces, Secrets and CRDs.
5. **apps:** Install the critical-path releases through
   [apps.yaml](helmfile/apps.yaml):

    ```text
    cilium -> coredns -> spegel -> cert-manager -> external-secrets
           -> flux-operator -> flux-instance
    ```

6. **kubeconfig:** Fetch the kubeconfig again. Verify its final server URL matches
   the intended cluster endpoint and that the VIP is reachable.

The personal bootstrap Secrets are the Azure credentials for External Secrets
and the Cloudflare tunnel ID, not 1Password Connect credentials.
[crds.yaml](helmfile/crds.yaml) renders Envoy Gateway, Grafana Operator, Kopiur,
Prometheus Operator and snapshot-controller CRDs. Installing CRDs does not make
their controllers, webhooks, image catalogs or backing services ready; retain
dependencies that enforce those readiness requirements.

Cilium's bootstrap overrides keep Hubble Relay/UI off until CoreDNS is
available. Its normal Flux-managed values can enable them afterward. Review
Helmfile overrides before rerunning `apps` on an existing cluster.

Stages perform real mutations, including forced server-side ownership changes.
Do not describe the whole bootstrap as safe to rerun indiscriminately.
The compatibility `just bootstrap` entrypoint forwards to Mise rather than
maintaining a separate bootstrap implementation.

## Chart sources and Flux handoff

The [release template](helmfile/templates/release.yaml.gotmpl) reads chart URLs
and versions from application manifests; the
[values template](helmfile/templates/values.yaml.gotmpl) reads their values.
The `path` release label handles layouts such as `flux-operator/instance`.

The release template reads inline `spec.chart.spec` OCI sources. All bootstrap
releases use that contract, including Cilium, CoreDNS, Spegel, cert-manager and
External Secrets. Keep their chart URLs and versions in the owning HelmRelease;
bootstrap does not maintain a second set of pins.

Flux then manages [the application tree](../kubernetes/apps/). Source-watcher
publishes app artifacts; the operator and its instance consume the verified
`flux-operator` ExternalArtifact. Recovery must install the required controllers,
CRDs and artifacts before switching a self-managing consumer to them. See the
[Flux recovery procedure](../docs/REBUILD-RUNBOOK.md).

## Application data restore

Bootstrap does not itself restore application data. Existing applications still
have mixed storage layouts; the shared components below describe adopted apps,
not an automatic conversion of every existing PVC or database.

### Kopiur

The [StatefulSet component](../kubernetes/components/kopiur/statefulset/) uses a
`Restore` volume-populator source and expects the app's chart to create a
`volumeClaimTemplate`. The default claim is `config-${APP}-0`;
`KOPIUR_CLAIM` overrides the template name. The component alone does not create
the application StatefulSet.

Its SnapshotPolicy references `ClusterRepository/nas01`, backed by the `kopiur`
bucket at `nas01.in.homeops.ca:9000`. `sourcePathOverride: /pvc/${APP}` preserves
snapshot lookup paths; verify that real snapshots exist at that path before
relying on a restore.

`onMissingSnapshot: Continue` permits an empty volume when no snapshot exists.
That is not proof of recovery and must not silently replace an existing app's
data. Test an isolated restore and verify its contents before a storage
ownership or Deployment-to-StatefulSet migration. Never delete a PVC to make a
refactor apply without explicit approval.

### CloudNativePG

The [CNPG component](../kubernetes/components/cnpg/) declares an app-specific
`${APP}-postgres` Cluster, not a shared database server. Its ObjectStore uses
`http://nas01.in.homeops.ca:9000`, bucket `cloudnative-pg`, app prefix
`${APP}` and Barman server name `pg${CNPG_MAJOR}`.

The default bootstrap is recovery. It requires a usable base backup and archived
WAL, plus the correct plugin, image catalog, credentials and compatible database
image/extensions. The existing operator is under
[database/cloudnative-pg](../kubernetes/apps/database/cloudnative-pg/);
do not copy dependency names or a `cnpg-system` namespace without creating and
verifying that operator layout first.

The optional [initdb component](../kubernetes/components/cnpg/initdb/) creates a
new empty database instead. It is for an explicitly new database, not a recovery
fallback. Verify the first base backup and WAL archive, then remove `initdb`
before a future rebuild. Database major upgrades and backup-prefix changes are
separate, tested migrations; changing a variable alone is not an upgrade plan.

## Incremental migration and commit gates

Small, independent commits can land before every application is refactored.
However, a component edit affects every existing consumer, and enrolling a new
application in a namespace build can deploy it immediately. Separate publishing
safe tooling/documentation from activating replacement infrastructure.

1. **Tooling and bootstrap contracts:** validate every Mise task group, exercise
   Azure injection with dummy secrets, and build both Helmfiles without
   applying. Preserve the bootstrap-only Hubble overrides and control-plane-only
   API checks. These offline checks do not replace an eventual controlled
   rebuild test.
2. **Shared foundations:** establish CRDs, operators and readiness dependencies.
   Compare the rendered identities and effective configuration of existing
   consumers before changing a shared component. Do not mix this with PVC
   renames or database recovery changes.
3. **Talos:** verify the imported original secrets bundle without rotation, use
   the canonical API hostname and pass offline validation with the supported Talos version.
   Privately compare all six rendered configs and dry-run each intended change
   before an approved canary. Native NUT shutdown remains a separate decision.
4. **Observability:** prepare VictoriaMetrics without pruning the working
   kube-prometheus-stack first. Inventory resource/CRD ownership, converter
   ownership, dashboards, storage/history and every direct Prometheus or
   Alertmanager consumer. Resolve duplicate controllers and public route names
   before any overlap. Compare scrape targets, queries, rule evaluation, alert
   delivery, silences, inhibitions and Watchdog. Use a parallel canary where
   ownership permits; otherwise plan an explicit handoff and tested rollback.
5. **Decommission:** remove old resources only after replacement acceptance,
   checking Flux prune inventories, finalizers and retained PVCs/backups.
6. **Application refactors:** schema comments, inline chart declarations and
   artifact-source conversions can be bounded mechanical batches only when
   renders preserve identities and effective settings. Keep storage, CNPG,
   Kopiur and cross-namespace ownership changes separate and app-by-app.

The authentication integrations this cluster needs are valid local exceptions.
Simplify repeated glue around the existing app-owned identity resources and
native blueprints; do not make two controllers own the same identity object or
remove permission/protocol boundaries just to shorten the YAML.

## Off-site recovery

These manifests name NAS01's local S3 endpoint. They do not establish that an
off-site R2 replication job exists, succeeds nightly or provides a one-day RPO.
Verify the actual copy schedule, last successful transfer, encryption material
and an off-site restore before relying on it. If NAS01 is unavailable, restore
the required buckets or deliberately update and validate the endpoint before
starting workloads that depend on them.

## UPS protection

NAS01's independent Compose NUT server exposes `ups01` and `ups02`. Its `talos`
user has only `upsmon secondary`; its password is the `UPSMON_PASSWORD` property
of `keyvault-kube/network-ups-tools`. The Kubernetes NUT/exporter deployment
remains read-only telemetry.

The Talos NUT extension and its configuration are a separate commissioning step.
The current client draft names `ups01`; it does not define a verified dual-feed
policy. Do not claim a 360-second shutdown threshold, a 20-second NAS delay or
automatic recovery from utility power without an attended test.

Do not enable TrueNAS's separate native UPS service or change UPS/PDU outlet
settings as part of bootstrap. The NAS01 observer remains independent of native
Talos clients: a secondary client can shut down its own node even when that
observer is unarmed. Follow the
[power-protection procedure](../docs/OOB-MANAGEMENT.md#graceful-cluster-shutdown-extended-outage)
for policy approval, rollback and attended shutdown/recovery verification.
