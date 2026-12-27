# VictoriaMetrics

The native stack chart manages the VictoriaMetrics operator, VMSingle, VMAgent,
VMAlert and VMAlertmanager. Application-owned resources live in
[app/](./app/); the shared Authentik proxy component is referenced from
[identity/](./identity/).

The [legacy release](../kube-prometheus-stack/app/helmrelease.yaml) still supplies
compatible rules, dashboards, and control-plane scrape configuration. Its unused
Services and self-monitors are disabled; the existing routes still go through
Authentik.

The app also owns the existing Alertmanager ExternalSecret, Grafana dashboards,
external-host ScrapeConfigs and Flux custom-resource metrics ConfigMap. Keep their
resource names, namespaces, dashboard identities and generated payload bytes when
changing ownership. Credentials come from Azure Key Vault through the `azurekv`
ClusterSecretStore; moving the ExternalSecret must not recreate or rotate its
target Secret.

## Migration boundaries

- Transfer Flux inventories with temporary prune guards. Remove the guards only
  after the previous inventory has released the resources and the new inventory
  owns the original UIDs.
- Alert delivery, metric queries and log ingestion are independent handoffs.
  Keep the existing producers and consumers running until their replacement has
  passed its own acceptance checks.
- VMAlert's `notifier.blackhole` cannot coexist with notifier URLs or a notifier
  configuration. The staging-only Helm post-renderer suppresses the chart's
  automatic Alertmanager connection; remove it only with the explicit
  notification handoff.
- Preserve effective Alertmanager routing, inhibition, receiver settings and
  active silences. Do not select converted legacy VMAlertmanagerConfigs in
  addition to the declared configuration.
- Keep the original Prometheus history volume until historical queries have been
  verified against the replacement. Do not use a datasource URL change as a
  substitute for a history migration.
- The one-time history backfill Jobs have completed and are no longer deployed.
  Keep the [source claim](./app/pvc.yaml) and [recovery snapshots](./app/volumesnapshot.yaml)
  until separately approved cleanup. Do not rerun the import as a layout change.
- The separate VictoriaLogs service retains its existing data volume, retention,
  authenticated access and syslog service identity until a qualified log
  migration. Do not copy upstream bootstrap/restore settings onto existing data.

Host exporters are managed on their hosts, not deployed by this app. Keep the
existing NAS01/NAS02/PVE01/PVE02 targets and KVM node-exporter port 9100; additional
scrapes require an actual compatible metrics endpoint and appropriate
authentication, not just an HTTP 200 response.
