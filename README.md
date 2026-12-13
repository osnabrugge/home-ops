<div align="center">

# Sean & Copilot's Home Operations

Talos Kubernetes, managed through GitOps.

[![Talos](https://kromgo.homeops.ca/badges/talos_version)](https://talos.dev)
[![Kubernetes](https://kromgo.homeops.ca/badges/kubernetes_version)](https://kubernetes.io)
[![Flux](https://kromgo.homeops.ca/badges/flux_version)](https://fluxcd.io)
[![Nodes](https://kromgo.homeops.ca/badges/cluster_node_count)](https://grafana.homeops.ca)
[![Ceph](https://kromgo.homeops.ca/badges/ceph_health_status)](https://grafana.homeops.ca)

</div>

## Overview

This repository manages a six-node Talos cluster and its supporting home
infrastructure. Three nodes are control planes and three are workers. Workloads
and Rook-Ceph storage share the Kubernetes hardware; NAS01 and NAS02 provide NFS,
and NAS01 also hosts the Garage S3 backup endpoint.

Git is the desired configuration, not proof of the running state. Bootstrap
tooling has been validated without rebuilding the cluster. VictoriaMetrics
collects alongside Prometheus, which still evaluates rules and serves the
canonical Grafana metrics data source. Native VMAlertmanager handles alert
delivery behind the existing Authentik-protected address. Metric history and log
migrations have separate acceptance checks. Badges show the running cluster when
their endpoint is available.

## Start here

| Guide                                                    | Purpose                                                                  |
| -------------------------------------------------------- | ------------------------------------------------------------------------ |
| [Bootstrap](bootstrap/README.md)                         | Prerequisites, Azure secrets, installation order and recovery boundaries |
| [Talos](talos/README.md)                                 | Node configuration, schematics, rendering and rollout safety             |
| [Rebuild runbook](docs/REBUILD-RUNBOOK.md)               | Detailed operational recovery procedures                                 |
| [Out-of-band management](docs/OOB-MANAGEMENT.md)         | KVM, PDU, host telemetry and UPS commissioning                           |
| [Authentication architecture](docs/AUTH-ARCHITECTURE.md) | Identity ownership and consumer integration                              |
| [AI workflows](docs/AI-WORKFLOW.md)                      | Supported agent/review paths and their authority limits                  |

Do not run bootstrap against the existing cluster as an upgrade procedure.
Production hosts, networking changes and destructive storage operations require
their own approval and tested rollback.

## Platform

| Area                 | Components                                                                                   |
| -------------------- | -------------------------------------------------------------------------------------------- |
| Operating system     | Talos Linux                                                                                  |
| Networking           | Cilium, BGP to the Brocade core, Envoy Gateway                                               |
| DNS and certificates | CoreDNS, OPNsense/LAN DNS, Unbound, cert-manager                                             |
| Secrets              | Azure Key Vault through External Secrets                                                     |
| Storage              | Rook-Ceph, OpenEBS local hostpath and NAS01/NAS02 NFS                                        |
| Application backups  | Kopiur/Kopia to Garage S3 on NAS01                                                           |
| Databases            | CloudNativePG with database-specific backup/recovery configuration                           |
| GitOps               | Flux Operator, source-watcher and application ExternalArtifacts                              |
| Image distribution   | Spegel                                                                                       |
| External access      | Cloudflare Tunnel and explicitly published Gateway routes                                    |
| Observability        | Prometheus evaluation, VMAlertmanager/Grafana, native VictoriaLogs; parallel VictoriaMetrics |
| Dependency updates   | Renovate and GitHub Actions                                                                  |

Container images are **not built here**. Personal image recipes belong in
[container-images](https://github.com/osnabrugge/container-images); reusable
recipes and contributions belong in the
[containers fork](https://github.com/osnabrugge/containers) of
[home-operations/containers](https://github.com/home-operations/containers).

## Repository layout and ownership

```text
bootstrap/       Initial cluster installation and critical-path Helm releases
talos/           Shared, role and node machine-configuration templates
infrastructure/  Host/cloud configuration and operator task definitions
scripts/         Reused operational helpers and validation
kubernetes/
  apps/          Namespace builds and application-owned resources
  components/    Shared defaults for recurring application requirements
docs/            Architecture, operating and recovery guides
```

[onedr0p/home-ops](https://github.com/onedr0p/home-ops) is the reference for
layout, style and reusable components. Prefer native chart/operator defaults
and the smallest configuration that meets this environment's requirements.
Keep necessary differences for Azure, networking, identity, sizing and existing
data; do not copy another cluster's identities or recovery assumptions.

Each application owns its complete configuration:

```text
kubernetes/apps/<namespace>/<application>/
  ks.yaml
  app/           Main release and its custom resources
  database/      Optional application database
  mcp/           Optional application MCP configuration
  <instance>/    Optional additional release or instance
```

Dashboards, MCPServers, HTTPRoutes, scrape resources, network policies, bucket
claims and alert rules belong with the application they describe, not with the
operator that supplies their CRD. Shared integrations need one explicit owner,
not duplicate resources under every consumer.

Application configuration payloads live under `app/resources/` and use native
Kustomize `configMapGenerator` entries rather than handwritten ConfigMap wrappers.
Keep existing ConfigMap names, keys and runtime bytes stable during layout-only
changes; credentials remain in ExternalSecrets.

App-owned MCP configuration can still deploy to `toolhive`: its namespace index
references the application's `mcp/` Kustomization. File ownership changes must
not implicitly move MCP services, credentials or Flux ownership between namespaces.
Standalone MCP integrations have their own app folders rather than sharing a
single `mcp-servers` artifact.

Moving a file must preserve the rendered resource's name, namespace, references
and ownership unless a migration is intentional. Cross-namespace MCP/identity
moves, PVC ownership changes, database upgrades and Deployment-to-StatefulSet
conversions are not mechanical refactors.

For a live Grafana resource, guard pruning before transferring Flux ownership,
then verify the original CR/dashboard UIDs, folder and content before removing
the guard. Deleting and recreating a dashboard CR can invoke its finalizer and
remove the shared dashboard.

The existing shared database has its own `database/postgres16` app folder.
Its historical cluster and Kustomization names stay unchanged to preserve
consumers, storage, credentials and recovery destinations; this is not a
PostgreSQL upgrade.

## GitOps and bootstrap

The `flux-system/flux-system` Kustomization reconciles the application tree.
The [Flux instance](kubernetes/apps/flux-system/flux-operator/instance/helmrelease.yaml)
lives beside its operator. Source-watcher publishes app-scoped artifacts; the
application Kustomizations consume their owning app's ExternalArtifact, including
the shared components it needs. Only the root sync follows the GitRepository
directly. The operator and instance consume the `flux-operator` ExternalArtifact.
The former `cluster-apps` owner and Konflate deployment have been retired.

Bootstrap installs the critical path:

```text
Cilium -> CoreDNS -> Spegel -> cert-manager -> External Secrets
       -> Flux Operator -> Flux Instance
```

Chart versions and values come from the application manifests, with explicit
bootstrap-only exceptions. An inline OCI conversion must preserve the source
contract and keep bootstrap working. CRD installation does not replace
controller readiness dependencies.
Omit native defaults such as `wait: false` and the standard Helm chart layer
selector. An omitted inline source interval inherits the HelmRelease interval;
keep an explicit polling override only when the environment needs it.

Single-consumer chart sources are inline. Authentik Operator retains its native
HTTP Helm repository because its vendor publishes the chart there, not to OCI;
do not add a mirror or build pipeline just to remove this small exception.

Merging to `main` can roll out changes within minutes. Use coherent, validated
commits with an inventory and rollback for ownership/storage transitions.
Do not publish an unfinished observability replacement simply because its files
render. Keep old monitoring and data until the replacement's scrape coverage,
queries, dashboards, rules, notifications and restore path have been verified.

## Kubernetes operator tasks

[Kubernetes Mise tasks](kubernetes/mise.toml) are the implementation for local
Flux operations, diagnostics, maintenance silences and compatibility secret
seeding. The retained `just kube` entrypoints forward quoted arguments rather
than keeping a second implementation. The private Just template/log helpers
likewise forward to the root Mise tasks.

List and validate definitions without running an operational task:

```sh
mise tasks ls --all
mise -C kubernetes tasks validate
```

`rbd-ro` is read-only by default and scans the existing six-node inventory.
It fails if any node or claim cannot be inspected. Explicit mode `1` collects
the complete scan before requesting Pod deletion, with Ceph required healthy
both before the scan and immediately before remediation. It is not `fsck`,
does not repair a damaged backup clone, and is not approval for storage repair.

The legacy `just kube view-secret` remains metadata-only, through Mise's
`--metadata-only` option. Native `mise run //kubernetes:view-secret` retains its
existing decoded-value behavior and requires the `kubectl view-secret` plugin.
Treat decoded output as credentials. Mutation, privileged debug, secret copying
and alert silencing still require their own authorization; a task definition
or successful stubbed test does not grant it.

## Network

The Brocade core routes trusted VLANs and peers with Cilium; OPNsense provides
firewall/NAT and restricted-network routing.

| Item                           | Address / identity                  |
| ------------------------------ | ----------------------------------- |
| Talos nodes                    | `192.168.42.51`–`192.168.42.56`     |
| Core BGP peer                  | `192.168.42.4`, ASN `64513`         |
| Cilium ASN / LoadBalancer pool | `64514` / `192.168.69.0/24`         |
| Kubernetes API VIP             | `192.168.69.120`                    |
| Internal / external Envoy VIPs | `192.168.69.121` / `192.168.69.126` |
| Kubernetes API hostname        | `k8s.in.homeops.ca`                 |

LAN resolution and public exposure are separate. A working internal hostname
does not prove an application is public. Gateway, DNS and certificate changes
need both LAN checks and an external test of the intended public surface.
IPv4 is the supported address family for homeops.ca overrides.

Detailed inventory belongs in [NetBox](https://netbox.homeops.ca/), including the
[rack elevation](https://netbox.homeops.ca/dcim/racks/?q=Rack01), rather than a
second hand-maintained disk/port inventory here.

## Operations

Mise registers all four task groups. Bootstrap, Talos, infrastructure and
Kubernetes Just entrypoints are compatibility wrappers for Mise.
List the repository tasks or run infrastructure tasks from the root:

```sh
mise tasks ls --all
mise run //infrastructure:kvm-active
mise run //infrastructure:kvm-switch k8s01
mise run //infrastructure:pdu-status k8s01
```

These tasks reuse the existing helpers and their credential locations and power
mapping restrictions. Power-off/reboot tasks retain confirmation; do not bypass
their guards. The hard-reboot task checks that the Talos API port closes and
reopens, not that Kubernetes or storage has fully recovered.

Before using `//bootstrap:` and `//talos:` commands, complete the offline
validation described in their guides. Preserve
the original cluster secrets; provider migration is not credential rotation.

GitOps does not carry encrypted Secret manifests or a second secret-store
fallback. External Secrets retains previously delivered values if Key Vault is
temporarily unavailable; a fresh bootstrap still requires authorized Azure access.

The identity for existing age-encrypted runtime-Secret backups is escrowed in AKV
as `secret-backup-age-key`. It is only for archive recovery, not Flux decryption.
Do not replace it while those archives remain within retention.

For cluster status:

```sh
flux get kustomizations -A
flux get helmreleases -A
kubectl get nodes
```

NUT monitor authentication, active telemetry and commissioned automatic shutdown
are different capabilities. See the power-protection guide before enabling a
native shutdown client or changing outlet behavior.

## Project work and contributions

Track work in [GitHub Project 4](https://github.com/users/osnabrugge/projects/4)
and repository issues. Keep incident history and changing task state out of the
front-page README. Git history retains the older activity log.

AI-assisted changes require the same review, evidence and production safeguards
as other changes. Preparing a manifest is not deploying it; a green controller
or review status is not proof of behavior or permission for an unattended merge.

Thanks to the [Home Operations community](https://discord.gg/home-operations),
[onedr0p/home-ops](https://github.com/onedr0p/home-ops),
[Flux Cluster Template](https://github.com/onedr0p/flux-cluster-template) and
[kubesearch.dev](https://kubesearch.dev/) for shared patterns and examples.
