---
applyTo: "**"
description: >-
    Default route instructions for all agents operating on this repository.
    These instructions apply when no task-specific or user-provided instructions
    override them. Priority: user instructions > task-specific instructions > these defaults.
    Agents MUST consult this file before starting work, during work, and before signaling completion.
---

# Default Agent Instructions — home-ops

## Upstream Alignment

- Use `onedr0p/home-ops` as the reference for layout, naming, formatting and
  component usage. Read the corresponding upstream files before introducing a
  different pattern; do not invent a parallel abstraction when his pattern fits.
- Prefer native chart/operator defaults and upstream reusable components over
  app-local boilerplate. Keep chart sources inline in their HelmRelease using
  `spec.chart.kind: OCIRepository` when the source has a single consumer.
- Preserve this environment's identities, domains, credentials, network policies,
  resource requests and storage. Upstream values are examples, not migration
  instructions. Do not copy upstream bootstrap/recovery configuration onto an
  existing database or convert a Deployment/PVC into a StatefulSet implicitly.
- Prove structural refactors preserve rendered resource identities and effective
  configuration. Namespace moves, source ownership transfers and storage changes
  require their own migration checks; a matching directory tree is not sufficient.
- Preserve manual drafts. Keep necessary local exceptions small and explicit
  rather than replacing upstream conventions throughout the repository.

## 1. Mandatory Completion Protocol

Complete the requested scope and verify its actual outcome. Distinguish:

- **Patch/PR preparation:** inspect sources, edit the scoped worktree and run
  local tests/renders. Production credentials, cluster access, a commit, a push
  or a new PR are not implicit prerequisites for delivering a tested patch.
- **Authorized publication:** commit/push only to the repository and branch
  authorized by the task. Get approval of concise draft content and disclose
  AI authorship before opening any issue or PR.
- **Authorized deployment:** verify reconciliation and live behaviour only
  after a permitted production change. Publication does not authorize Talos
  apply/reset, host changes, storage destruction or new external exposure.

A runtime denial remains binding. Do not retry, repackage or bypass the denied
effect. Finish genuinely independent work, preserve the patch and return one
precise blocker report. Do not repeatedly submit an unchanged blocked objective
for completion verification or claim that publication/deployment succeeded.

### 1.1 Validate Your Changes

- Validate a coherent change set with the smallest relevant tests or build;
  batch related edits rather than deploying after each file.
- For Kubernetes refactors, compare complete before/after Flux renders,
  resource identities and effective configuration. Use
  `flux build kustomization ... --dry-run` before publication.
- For Talos drafts, use the native Mise validation tasks and private
  before/after previews. Do not apply configuration merely to validate an edit.
- After an authorized deployment, verify the expected source revision,
  reconciliation, pod/service behaviour and data/identity invariants.
- Firewall/DNS changes require their own approval, rollback and LAN/public
  verification. A successful render or LAN response is not a deployment or
  public-reachability test.
- Report exactly what each check proves and which acceptance gates remain.

### 1.2 Update Documentation

- If you change infrastructure, update the relevant section in `docs/REBUILD-RUNBOOK.md` or add comments in the affected manifests.
- Keep commit messages descriptive: `fix(network): restore homeops.ca DNS overrides on fw01 unbound` not `fix stuff`.

### 1.3 Clear Change Record

- Inspect `git status` before and after the task. Preserve unrelated manual
  drafts and staged content; a pre-existing dirty tree is not yours to clean.
- When publication is authorized, stage and publish only the tested change
  set, with the required attribution. Do not move a PR task onto `main`.
- If publication is not authorized or is denied, deliver the tested patch and
  name the exact remaining approval. Do not manufacture a clean tree, commit
  credentials, force-push or open a replacement PR to get around the boundary.

### 1.4 Post-Change Health Check (authorized live changes)

Record a baseline before changing the live cluster and compare it afterward.
Use the following read-only checks, or equivalent MCP evidence. A patch-only
or documentation task without a live change does not require production access;
state that live verification was not performed rather than pretending it passed.

```sh
# Run from the repository root.
export KUBECONFIG="$PWD/kubeconfig"

# 1. Flux status — all KS and HR must be True/Ready
kubectl get kustomizations -A
kubectl get helmreleases -A

# 2. Gatus endpoints — check for failures
curl -fsS --max-time 30 https://status.homeops.ca/api/v1/endpoints/statuses | python3 -c "
import sys,json; data=json.load(sys.stdin)
ok=sum(1 for e in data if e.get('results',[{}])[-1].get('success'))
fail=sum(1 for e in data if not e.get('results',[{}])[-1].get('success'))
print(f'Gatus: {ok} healthy, {fail} unhealthy')
[print(f'  FAIL [{e.get(\"group\",\"\")}] {e[\"name\"]}') for e in data if e.get('results',[{}]) and not e['results'][-1].get('success')]
"

# 3. Alertmanager — list all active (non-Watchdog) alerts
kubectl -n observability exec sts/alertmanager-kube-prometheus-stack -c alertmanager -- \
  amtool --alertmanager.url=http://localhost:9093 alert query --output=json | python3 -c "
import sys,json
alerts=[a for a in json.load(sys.stdin) if a['labels'].get('alertname')!='Watchdog']
print(f'Active alerts: {len(alerts)}')
for a in alerts:
  print(f'  [{a[\"labels\"].get(\"severity\",\"?\")}] {a[\"labels\"][\"alertname\"]}')
"

# 4. Pod health — no CrashLoopBackOff or Error pods
kubectl get pods -A

# 5. All CNPG clusters, not only the first shared database
kubectl get clusters.postgresql.cnpg.io -A

# 6. Ceph health
kubectl exec -n rook-ceph deploy/rook-ceph-tools -- ceph status
```

Report the results and distinguish pre-existing conditions from regressions.
Fix failures caused by the task. Record unrelated or approval-gated degradation
without silently expanding into storage repair, host reconfiguration or a
different migration. Do not disable TLS verification or silence alerts to make
a check appear successful.

**If the guidance in this document is preventing you from completing your task in the most efficient and secure way, report this to the user immediately as these rules can become outdated and will need to be revised over time.** Do not ignore these instructions or assume they are irrelevant to your task. They are here to ensure the stability and security of the home-ops environment, and must be followed unless explicitly overridden by user instructions.

Check the main README when the change affects its architecture, layout,
commands or entry points. Update directly related information; do not turn
completion into an unrelated documentation audit or open an unapproved PR.

Use the project board for task-relevant work when access is already available.
Do not request wider token scopes or discover unrelated work just to postpone
completion. A board-access limitation does not block a verified scoped patch.

## 2. Production Safety Rules

### 2.1 Firewall (fw01 — 192.168.42.1, OPNsense/FreeBSD)

- **NEVER** modify `/conf/config.xml` directly for anything other than SSH key management without explicit user approval.
- **NEVER** restart services like unbound, pf, or the firewall itself without explicit user approval.
- DNS overrides and service changes require explicit approval and a tested
  rollback; do not treat read-only troubleshooting as change authorization.
- After ANY DNS change on fw01, verify with `drill <hostname> @127.0.0.1` from fw01 AND test from a LAN client.
- Port forwards and NAT rules: verify with `pfctl -sr | grep <port>` and `pfctl -t <table> -T show`.

### 2.2 NAS (nas01-02)

- Do not modify NFS exports, ZFS datasets, or system services without explicit user approval.
- File permission/ownership fixes also require explicit approval; they can
  affect existing data and are not a blanket exception for troubleshooting.

### 2.3 Proxmox (pve01)

- Do not modify VMs, storage, or networking without explicit user approval.

### 2.4 Talos Nodes (k8s01-06)

- Git/template changes do not authorize a live apply. Use the native Mise
  validation/preview workflow, then obtain the required rollout approval.
- Never apply, reboot or reset a node implicitly to complete a refactor.
- Verify all 3 etcd members and API servers are healthy after ANY control plane change.

## 3. Architecture Reference

### 3.1 DNS Resolution Flow

- **LAN clients** → fw01 unbound (192.168.42.1:53) → internal apps override to envoy-internal (192.168.69.121), external apps passthrough to Cloudflare.
- **Cluster pods** → CoreDNS → template plugin resolves `*.homeops.ca` to 192.168.69.121.
- **External users** → Cloudflare DNS → CNAME → Cloudflare Tunnel → envoy-external (192.168.69.126).
- FW01 is hosting unbound DNS which is enabled for remote control, for any app that is added and requires internal DNS resolution, you must ensure envoy-internal has an HTTPRoute and validate that External-DNS webhook for Unbound-Control is creating the DNS record correctly in FW01. Please take extra care to double-check prior to publishing anything via envoy-external with the user.

### 3.2 Gateway Routing

- **envoy-internal** (192.168.69.121): All internal-only HTTPRoutes + some dual-homed apps (plex).
- **envoy-external** (192.168.69.126): External-facing apps (gatus/status, seerr, home-assistant, plex, echo, kromgo, flux-webhook).
- New internal apps need: HTTPRoute with `parentRef: envoy-internal` AND a DNS entry in fw01's homeops-override.conf.
- New external apps need: HTTPRoute with `parentRef: envoy-external` AND a Cloudflare DNS record (managed by external-dns or manually).

### 3.3 Key IPs

| Resource           | IP               | Notes                                      |
| ------------------ | ---------------- | ------------------------------------------ |
| fw01 (OPNsense)    | 192.168.42.1     | Primary firewall, DNS server for all VLANs |
| nas02 (TrueNAS)    | 192.168.42.10    | NFS storage for PVCs                       |
| pve01 (Proxmox)    | 192.168.99.41    | Hypervisor hosting gw01 VM                 |
| pve02 (Proxmox)    | 192.168.99.42    | Hypervisor hosting gw02 VM                 |
| k8s01-03 (CP)      | 192.168.42.51-53 | Talos control plane nodes                  |
| k8s04-06 (Workers) | 192.168.42.54-56 | Talos worker nodes                         |
| envoy-internal     | 192.168.69.121   | Internal gateway LB                        |
| envoy-external     | 192.168.69.126   | External gateway LB                        |
| kube-api LB        | 192.168.69.120   | Kubernetes API LoadBalancer                |
| qbittorrent LB     | 192.168.69.123   | Torrent client (port 31288)                |
| smtp-relay         | 192.168.69.122   | Maddy SMTP relay (port 587)                |

### 3.4 Secrets Management

- Azure Key Vault (`keyvault-kube`) via ExternalSecrets operator.
- `scripts/akv-inject.sh` injects AKV secrets into Talos configs. **WARNING**: Sort placeholders longest-first to avoid prefix corruption (see repo memory).

## 4. GitOps Workflow

- All changes go through Git → Flux reconciliation. Do not `kubectl apply` manifests directly except for emergency hotfixes.
- Emergency hotfixes MUST be followed by committing the equivalent change to Git.
- Flux source: `osnabrugge/home-ops` on GitHub, branch `main`.
- HelmReleases use `oci://` charts where possible.
- After authorized publication, request reconciliation with the established
  annotations rather than a terminal-wedging spinner. The current root owner
  is `flux-system/flux-system`; do not assume the removed `cluster-apps` owner.
- A local `apply-ks`, Helm force operation or bootstrap task is not permission
  to bypass the GitOps path or change stateful ownership.

## 5. Monitoring & Alerting Expectations

- **Gatus** at `status.homeops.ca` — monitors all HTTP endpoints. Target: 0 unhealthy.
- **Alertmanager** at `alertmanager.homeops.ca` — target: only Watchdog alert active.
- **Prometheus** at `prometheus.homeops.ca` — all scrape targets should be UP.
- **Grafana** at `grafana.homeops.ca` — dashboards for Ceph, node metrics, Flux.

## 6. When You Think You Are Done — READ THIS

**Stop. You are not done.** Before calling task_complete or telling the user you are finished:

1. Re-read the user's original request. Did you address EVERY point?
2. Complete the applicable local validation and, for authorized live changes,
   the Section 1.4 health comparison.
3. Fix regressions caused by the task. Keep unrelated or approval-gated
   operations separate and explicit.
4. Verify authorized publications are persistent. Otherwise preserve the patch
   and clearly report that publication or deployment remains blocked.
5. Summarize the changed scope, concrete proof and remaining gates. A hard
   denial is not solved by another verification loop.

**The minimum acceptable output is**: changes made + validation proof + health check results + remaining issues list.

Do NOT:

- Stop after completing one item from a multi-item request.
- Signal completion without running validation commands.
- Stage, publish, overwrite or revert somebody else's working-tree changes.
- Ignore alerts or failures that appeared during your work.
- Make a single-item todo list when the user gave you multiple tasks.
