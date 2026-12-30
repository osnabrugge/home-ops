# Backups (kopiur)

Every PVC backup in this cluster is taken by **kopiur**, which drives Kopia against a
single S3 repository. There is no tiering — every app uses the same repository, the
same hourly cadence and the same retention.

## Repository

One `ClusterRepository`, **`nas01`**, defined in
`kubernetes/apps/kopiur-system/kopiur/repository/clusterrepository.yaml`:

|                 |                                                                              |
| --------------- | ---------------------------------------------------------------------------- |
| Backend         | S3 (Garage on nas01), `nas01.in.homeops.ca:9000`, TLS disabled               |
| Bucket / prefix | `kopiur` / none                                                              |
| Credentials     | `kopiur-repository-secret` in `kopiur-system` (from Azure Key Vault via ESO) |
| Maintenance     | quick hourly (`0 * * * *`, 10m jitter), full daily 03:00 (1h jitter)         |

## Opting an app in

Add the `components/kopiur/backup` component to the app's `ks.yaml`. Add
`components/kopiur/secret` **once per namespace** — movers run in the app's namespace
and need the repository credentials there.

The schedule is **not** configurable per app: `components/kopiur/policy/snapshotschedule.yaml`
hardcodes `cron: H * * * *`. The `H` is a per-app hash, so schedules spread
themselves across the hour rather than all firing at :00.

`postBuild.substitute` knobs, all optional:

| Variable                      | Default              | Purpose                                                           |
| ----------------------------- | -------------------- | ----------------------------------------------------------------- |
| `KOPIUR_PVC`                  | `${APP}`             | Source PVC when it isn't named after the app                      |
| `KOPIUR_CAPACITY`             | `5Gi`                | Mover cache size                                                  |
| `KOPIUR_STORAGECLASS`         | `ceph-block`         | Storage class for the staged clone                                |
| `KOPIUR_ACCESSMODES`          | `ReadWriteOnce`      | Access mode for the staged clone                                  |
| `KOPIUR_SNAPSHOTCLASS`        | `csi-ceph-blockpool` | VolumeSnapshotClass used for staging                              |
| `KOPIUR_PUID` / `KOPIUR_PGID` | `1000`               | Mover UID/GID — must be able to READ the source                   |
| `KOPIUR_IGNORE_FILE_ERRORS`   | `false`              | Complete with errors instead of failing when a file is unreadable |

### StatefulSet claims

For a chart-owned StatefulSet claim, use `components/kopiur/statefulset` instead
of `backup`. It creates only the policy, schedule and Restore; the chart owns the
claim template. `KOPIUR_CLAIM` defaults to `config`, selecting
`<claim>-<APP>-0`. Miru sets it to `data`, so its policy targets `data-miru-0`.
The source path remains `/pvc/<APP>` independently of that PVC name.

This component uses the existing `nas01` repository, UID/GID and retention
defaults, an `openebs-hostpath` mover cache, hourly snapshots and daily quick
verification. `KOPIUR_STAGING_ACCESSMODES` overrides the staging access mode.
It does not replace existing Deployment PVCs or migrate their data.

Before provisioning a new claim, the Restore checks for a matching snapshot.
`onMissingSnapshot: Continue` permits an empty first boot when none exists; it
is not proof that data has been recovered. Gate Flux readiness on the app's
HelmRelease, not a dormant populator attached to an already-bound claim.

Miru's generated encryption key is a raw Azure Key Vault value named `miru`,
not a JSON object. Its ExternalSecret reads that value directly; the
`IfNotExists` PushSecret preserves the existing key. Back up the application
data and retain this key together; do not generate a replacement during restore.

## Retention

Set once in `components/kopiur/policy/snapshotpolicy.yaml` and applied to every app:
`keepLatest: 3`, `keepHourly: 24`, `keepDaily: 7`, `keepWeekly: 4`.

Failed runs are retained separately by `failedJobsHistoryLimit: 10` per schedule, so up
to 10 `Failed` Snapshot objects per app is **expected** and is not a leak. Do not bulk
delete them; they are the forensic trail.

## Mover permissions

The mover runs as uid/gid 1000 by default and must be able to read the source data.

- If some files are unreadable but the rest matter, set `KOPIUR_IGNORE_FILE_ERRORS: "true"`.
- If the data is root-owned `0600`, that is not enough — the run would "succeed" while
  silently skipping those files. Set `KOPIUR_PUID`/`KOPIUR_PGID` to `0` **and** annotate
  the namespace `kopiur.home-operations.com/privileged-movers: "true"`, which kopiur
  requires as an explicit opt-in because it permits root movers for the whole namespace.
  `printing` is currently the only namespace that does this (printguard's `state.json`).
- Changing the mover UID orphans the existing cache PVC, which stays owned by the old
  UID. The mover drops `CAP_DAC_OVERRIDE`, so even root then gets permission denied on
  `/var/cache/kopia`. Fix by re-owning the cache, or delete it — it is regenerable.

LiteLLM and Proxmox Datacenter Manager use per-run mover caches so their
streaming backups can schedule on any eligible node. Their original
persistent caches and application PVCs are retained.

## Restore (manual)

The `backup` and `statefulset` components include a `Restore` populator for fresh
claims. A bound PVC with an older data source does not automatically use it; do
not recreate that PVC merely to make the dormant Restore ready.

For an existing app, provision a separate restore target and verify its contents
before an explicitly approved data cutover. Keep the original PVC and backups
intact throughout verification.

VictoriaLogs retained `server-volume-victoria-logs-0` during the writer handoff.
Its proposed `vlsingle` backup and restore movers use UID 1000 and filesystem
group 2000, not the metrics writer's 65534. The backup must read that retained
claim; do not make a new claim just to match the upstream name. Prove a
nonempty snapshot and an isolated restore before calling this backup usable.

## CNPG component prerequisites

`database/shared-postgres` uses `components/cnpg` for one two-instance
PostgreSQL 17 cluster. Keep each consumer's Database, DatabaseRole and
ExternalSecret beside `app/` in `database/`; Flux applies them in the database
namespace. A DatabaseRole uses `password.mode: secret` with the existing app
credential and retains the SQL role if its declaration is removed. The
`shared-` resource names distinguish the new declarations from the retained
ones; they do not change the SQL names.
The operator, image catalog and Barman plugin are delivered from
`kubernetes/apps/cnpg-system/cloudnative-pg`, as upstream does. Their Flux
Kustomizations live in `cnpg-system`; the existing Helm releases still target
`database` to preserve their webhook, plugin and release identities. Consumers
depend on `cloudnative-pg-catalog` and `cloudnative-pg-plugin` in `cnpg-system`.
Use the catalog entry for the existing PostgreSQL major during a migration.
The Barman missing-metric rule applies to the component's `*-postgres` scrape
jobs. LiteLLM and Kritika still use Kopiur instead.
Kritika uses the shared Cluster manifest with an in-place compatibility patch
for its PostgreSQL 18/VectorChord image, singleton storage, headless Service
and existing backup method. It does not adopt upstream's PostgreSQL 19 bootstrap.

The default recipe recovers `<APP>-postgres` from its Barman archive. It does
not silently fall back to an empty database. Add `cnpg/initdb` only for an
intentional first boot; this removes the recovery configuration and the
empty-archive-check bypass. Remove that overlay once a usable base backup exists.
The overlay uses a native `VMRule` so Flux prunes the bootstrap alert with it;
the VictoriaMetrics `VMRule` CRD must be installed before using the overlay.
For imported clusters, retain `CNPG_BOOTSTRAP_DATABASE: app` so CNPG's bootstrap
account remains separate from the app's managed DatabaseRole.

Before deploying any consumer:

- Provision the separate `cloudnative-pg` bucket on Garage and grant the
  existing `truenas-s3` key read/write access. That application key cannot
  create buckets; bucket administration needs separately authorized access.
  This prerequisite was completed on 2026-12-10: the unchanged application
  credentials passed an isolated PUT/GET/LIST/DELETE round trip. Garage uses
  `us-east-1`; existing bucket grants were preserved, with no new owner or
  bucket-creation permission. This object test is not a database recovery test.
- Confirm the archive destination `s3://cloudnative-pg/<APP>/` and per-major
  server name `pg<CNPG_MAJOR>` belong to this cluster. Never redirect an existing
  cluster into another database's archive.
- Verify credentials, catalog major, capacity and restore availability.
- Keep existing database names, PVCs, credentials and archive destinations until
  a separately verified migration is ready. Merely adding the catalog and plugin
  does not upgrade existing databases or migrate their backup format.

The former `database/postgres16` and the six per-app sources are hibernated.
Their backup schedules are suspended and their databases remain write-fenced.
CNPG removes their Pods but retains their Cluster objects, PVCs and archives.
All seven recovery copies are retained outside Flux management.
For these retired clusters only, pause CNPG reconciliation after hibernation
so the unused `-r`, `-ro`, and `-rw` Services can be removed without being
recreated. To rehydrate for recovery or inspection, remove both the
`cnpg.io/reconciliationLoop` and `cnpg.io/hibernation` annotations.
CNPG recreates the Services when reconciliation resumes. Never redirect clients
to these copies: they do not include writes committed after cutover.

## Repository credential ownership

The single shared credential definition lives with Kopiur in
`kubernetes/apps/kopiur-system/kopiur/credentials`. Namespace roots opt into
that component while movers run in their workload namespace. In `kopiur-system`,
only the `kopiur-repository` Kustomization includes it. Do not add it to that
namespace root as well: both would own the same ExternalSecret. The canonical
`kopiur` password and `truenas-s3` credentials were verified against the existing
Secret values before consolidating the definition; this is not a key rotation.

Do not enable `ClusterRepository.spec.execution.mode: Central` merely because
the CRD accepts it. The live API currently drops `dataSourceRef` when it contains
a namespace, even though the RBD external-provisioner enables the corresponding
feature. The pending Talos configuration requires a separately approved rollout.
Before removing namespace-local credentials, prove that a server-side dry run
preserves the cross-namespace reference, verify the CSI feature gate, and complete
a real central snapshot and restore. Keep the existing local mode until then.

The Deployment-claim `kopiur/backup` component composes `kopiur/policy` instead of
duplicating its policy and schedule. `KOPIUR_CACHE_CAPACITY` can separate cache
size from the data claim's `KOPIUR_CAPACITY`; without that override, existing
consumer settings retain their previous meaning. Repository cache budgets fit
the smallest retained 1Gi cache: 128MiB content plus two 256MiB metadata budgets.
This changes eviction budgets, not PVC sizes, repository retention or backup data.

Use the claim-creating helper only when the app should own its PVC. Existing
bound claims are kept with `IfNotPresent`; their immutable restore provenance
must not be rewritten. Grafana and Gatus use policy-only components so their
current claim owners remain unchanged. Rebuildable model/index caches and
application-specific stream backups can legitimately retain local PVC manifests.
Do not add unnecessary backups or transfer a live PVC to Helm merely to remove
a file. Health checks should gate the service and its real dependencies, not a
dormant Restore waiting for a future claiming PVC.

## Parallel metrics validation

VictoriaMetrics initially runs beside kube-prometheus-stack. Prometheus still
owns alert delivery, exporters and Grafana dashboards; the VM converter does
not add owner references to its converted monitoring resources. The VM release
does not replace Alertmanager or VictoriaLogs, and creates no HTTPRoutes.
It uses the community images without the copied enterprise downsampling option.
VMAlert evaluates the converted Prometheus rule set in shadow mode: its notifier
is a black hole, not Alertmanager. Recording-rule results are written to the
parallel metrics store for query comparison. Grafana's additional `VictoriaMetrics`
data source is not the default and does not replace the existing data source UID.

The new `vmsingle-victoria-metrics` claim is independent of Prometheus storage.
Its `vmsingle` Kopiur policy permits an empty first boot when no snapshot exists;
this is not a migration or historical metrics import. The existing Prometheus
and VictoriaLogs volumes remain the rollback sources. Compare collection,
queries, alerts and dashboards before any cutover or decommissioning.

## History

- **2026-10-24** — moved the existing Garage repository from
  `default-bucket/home-ops/` to the root of `kopiur`, matching onedr0p. Kopiur's
  controller and Flux reconciliation were paused while all 25,395 objects
  (60,702,954,882 bytes) were copied through S3 and verified with matching MD5
  checksums and zero differences. The old prefix is retained for rollback; do not
  delete it until at least a week of successful backups and a separate cleanup
  approval. Suspending Flux alone does not stop Kopiur's runtime writers.
- **2026-07-06** — migrated from VolSync to kopiur. VolSync's CSI `Snapshot` copyMethod
  on rook-ceph **1.20.1** intermittently fenced RBD volumes read-only (recoverable by a
  clean pod remount) and occasionally corrupted the ext4 filesystem, needing a manual
  `fsck`.
- **2026-09** — repository moved from the old NFS-backed Kopia repo on `nas02` to
  **Garage S3 on nas01**. The pre-migration Snapshot records still resolve to a
  `ClusterRepository nas02` that no longer exists; they are annotated
  `kopiur.home-operations.com/skip-snapshot-cleanup: "true"` so retention can release
  them without needing the dead repository. The old repo data is retained on `nas02`
  until manually reclaimed.
