# AI workflow and escalation

Updated 2026-12-06. This is the reusable operating policy, not an incident journal.
Current infrastructure facts, handoffs and upstream observations belong in MCP.

## Start here: what each application actually does

These are different layers, not one commissioned fleet of autonomous agents.
An idle gateway dashboard is not a scheduler, and a successful repository index
is not a completed PR review.

| Component             | Current role                                                                                                     | What it does not do                                                                               |
| --------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| VS Code / Copilot SDK | Interactive engineering through the selected Copilot model and authorized MCP tools                              | It is not automatically routed through either cluster model gateway                               |
| Kritika               | Repository indexing and automatic main-branch PR reviews for owner-enabled public repositories                   | It does not autonomously create fix PRs; approvals and merges still require completion safeguards |
| LiteLLM               | The active local advisory's model/MCP gateway, with scoped keys and request limits                               | Its gateway and optional admin UI do not themselves run an agent loop                             |
| LiteLLM Operator      | An inactive draft, not a deployed controller                                                                     | It is not required to run the current chart-managed LiteLLM proxy                                 |
| Bifrost               | A separate local-only gateway evaluation                                                                         | No scheduled production client is routed through it; old test activity is not ongoing agent work  |
| Ollama                | Shared local model serving for the advisory's Qwen model and Kritika's Granite embeddings                        | It is not a PR reviewer, MCP lifecycle controller or task scheduler                               |
| memory-service        | The active semantic memory MCP, using local MiniLM embeddings; the legacy graph remains available for comparison | It is used by explicit memory-tool calls, not automatically by the inference gateways             |
| Memini                | A staged alternative memory application, excluded from the AI namespace Kustomization                            | It is not deployed, does not back the current memory-service connection and has no live dashboard |
| ToolHive              | MCP server lifecycle, transport proxies and caller/backend authorization boundaries                              | It is not an LLM inference gateway; its operator is not a universal browser dashboard             |
| The triage CronJob    | Two fixed evidence checks and a bounded local explanation at minutes 7 and 37                                    | It cannot repair infrastructure, publish issues or make arbitrary tool plans                      |

The deliberately simple active paths are:

```text
Owner -> VS Code / Copilot SDK -> authorized MCP endpoints -> backend permissions
                              -> memory-service / retained memory graph

Scheduled SMART advisory -> LiteLLM -> private Ollama generation model
                        -> one allowlisted existing Kubesearch MCP

Kritika -> shared private Ollama embedding model -> its repository index
        -> isolated per-run Jobs -> approved zero-price review gateway
        -> automatic current-head GitHub reviews; owner-requested reruns remain available

Bifrost -> local Ollama evaluation only; not in the paths above
```

LiteLLM and Bifrost overlap as inference gateways. LiteLLM remains the active
gateway because the actual constrained advisory contract works there; the
Bifrost attempt was rolled back after that contract failed. Keep Bifrost
identified as an evaluation, not a required hop or a claim of useful continuous
activity. Do not add another operator, model provider or gateway to resolve this
confusion. Consolidation or retiring the evaluation is a separately reviewed
change, not something to do by silently rerouting working clients.

### Upstream alignment and consolidation

Use `onedr0p/home-ops` for manifest layout and component conventions, with other
operators' repositories as implementation references rather than additional
stacks to deploy. [bjw-s replaced LiteLLM with Agent Gateway](https://github.com/bjw-s-labs/home-ops/commit/ddb28fdee340bea79cd1a94f7a6c6e0fab3b55b8);
his current deployment uses the standalone Agent Gateway chart for keyed LLM
and MCP routing. This is a migration candidate, not an already-commissioned
replacement here.

- Consolidate to one production inference gateway. Retire the unused Bifrost
  evaluation before adding another permanent gateway; preserve its SQLite PVC
  and configuration until an explicit data-retention decision.
- Keep LiteLLM until its actual scheduled client passes the same contract against
  a replacement: the restricted key, one allowlisted MCP tool, bounded local
  generation, strict evidence-derived JSON, and explicit failures. Both the
  `/mcp` transport and `/v1/chat/completions` path must work; an OpenAI-compatible
  model response alone is not equivalence. Keep Kritika's free-only review
  policy separate rather than silently routing it through the replacement.
- Do not promote Memini just to match upstream. First verify backup/restore and
  memory read/write round trips, then explicitly migrate the active memory
  connection. The working MiniLM service remains authoritative until then.
- Kritika reviews automatically. Routine Renovate patch/digest updates use the
  completion guard described below; major, identity, storage and node upgrades
  remain manual.

LiteLLM's machine endpoint publishes only keyed `/v1` and `/mcp` paths plus
liveness, not `/ui` or its management APIs. The separate LAN-only
`litellm-admin.homeops.ca` front door uses Authentik's full proxy for the
existing owner/administrator binding. Its identity and route reconcile
independently; an identity-provider outage does not gate the working inference
gateway. The native LiteLLM administrator login still applies after Authentik:
this is protected dashboard access, not Enterprise OIDC or identity auto-linking.
Bifrost has its own private native admin dashboard. Kritika has a separate
review/index dashboard. ToolHive's MCP management facilities do not mean a
cluster browser console has been deployed. Human login and machine API keys
are separate concerns; see [the authentication strategy](AUTH-ARCHITECTURE.md).

### What to use day to day

- Keep using VS Code/Copilot for interactive engineering. It already has its
  selected model and authorized MCP connections; cluster inference is optional.
- The scheduled SMART advisory runs without dashboard interaction. Inspect its
  Job logs for the two measured checks and its explanation, not a repair queue.
- Use Kritika for reviewing an existing, explicitly approved PR, not generating
  new fix PRs. Indexing builds retrieval context; it does not create review work.
  Automatic main-branch reviews are enabled for owner-selected public repositories.
  Manual reruns remain available; automatic approval is not enabled by this change.
  Select **Authentik** for native sign-in, or use the **Kritika native login**
  portal entry; the existing Authentik session is reused without another password.
- Open [LiteLLM administration](https://litellm-admin.homeops.ca/ui/) on the LAN,
  then complete Authentik and the existing native administrator login. Use the
  dashboard to inspect gateway requests, keys and budgets; Copilot and Kritika
  traffic still do not pass through LiteLLM. Local recovery access remains
  `kubectl -n ai port-forward --address 127.0.0.1 service/litellm 4000:4000`
  with the repository kubeconfig, then open `http://127.0.0.1:4000/ui/` and use
  approved administrator credentials, not the advisory's restricted key.
  This bypasses only the browser front door on a local authorized connection,
  not LiteLLM's native credentials. It does not commission native OIDC.
- Bifrost remains an evaluation with no scheduled production client. Its idle
  dashboard is expected; do not add another agent just to populate it.
- Use [AI Operations in Grafana](https://grafana.homeops.ca/d/homeops-ai-operations)
  for available/missing replicas, CPU, memory, restarts and the actual time since
  the scheduled advisory last succeeded. Its links lead to the separate native
  review/gateway consoles. Health panels do not measure token usage or review quality.
- The configured `memory-service` MCP connection still targets the Doobidoo
  service, not Memini. Both that service and the retained graph can be queried
  directly through MCP. Memini's manifests and Grafana import are staged only;
  its namespace entry is commented out. Its staged OpenRouter embedding route
  must not be activated as an accidental paid dependency or a second unplanned
  memory migration.

Neither a GPU nor an OpenRouter top-up completes these workflows. The current
small local model is inadequate for general tool planning; a separately approved,
capped API-model evaluation can test that requirement before buying hardware.
Kritika already has a guarded free-only review path. A better model does not
replace trigger configuration, publication approval, backend permissions,
evaluation or identity lifecycle management.

### LiteLLM: first local request

After dashboard login, create a separate local-chat client key restricted to
`local-triage`, the chat/model-list routes, a short expiry and request/token limits.
Do not use the master key, copy the reconciler-owned advisory key, or grant MCP
and management routes to this client. Store the new key through the approved
secret mechanism, then supply it as `LITELLM_API_KEY` in the client environment.

```bash
curl --fail-with-body --silent --show-error \
  https://litellm.homeops.ca/v1/chat/completions \
  -H "Authorization: Bearer ${LITELLM_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "local-triage",
    "messages": [{"role": "user", "content": "Reply with a short greeting."}],
    "max_tokens": 128,
    "reasoning_effort": "none"
  }'
```

Use `reasoning_effort: none` for this small local model, as the existing advisory
does. A short request without it can spend its whole output budget on reasoning
and return HTTP 200 with empty answer content. Check the actual reply, not only
the HTTP status. The native JSON-schema/no-thinking connectivity check returned
`{"status":"READY"}` using 37 tokens; anonymous requests returned 401 and an
unapproved model returned 403. This is local gateway acceptance, not general
model-planning or review-quality certification.

Inspect the dashboard's usage/log views with a time range containing these
requests. Only clients using this gateway appear there; Copilot and Kritika
traffic still do not. Dollar budgets on a zero-priced local model do not replace
request/token limits or authorize adding a paid provider.

### Observability is also a separate layer

The existing Prometheus/Grafana and VictoriaLogs collection stack should remain
the default. ToolHive has a Prometheus telemetry configuration, and Kritika and
database metrics have their own monitoring resources. That does not establish
complete inference metrics, request traces or healthy log storage for every AI
app. Bifrost's telemetry plugin and retained SQLite usage records are not proof
of an OpenTelemetry collector or distributed traces being wired.

Use native scrape endpoints/ServiceMonitors for rate, errors, latency, tokens
and queue status; retain application logs in the existing log pipeline. Restore
VictoriaLogs storage before calling that pipeline healthy. OpenTelemetry can
add correlated request/run traces through an explicitly configured collector
and trace backend, but is not required merely to make a gateway or dashboard
work. No new trace platform or paid observability service is selected here.
Never capture provider keys, MCP credentials, prompts or repository content in
general telemetry by default.

### Operating contract and data protection

- Interactive Copilot/MCP work does not appear in LiteLLM or Bifrost usage.
  Their dashboards measure their own clients, not everything this assistant does.
- The scheduled advisory checks NAS SMART scrape transport and one fixed tool
  lookup. Its `NO_ACTIVE_FAILURE` result is scoped to those checks, not a clean
  bill of health for disks or the Kubernetes cluster. It cannot remediate alerts.
- Kritika indexes repositories and reviews queued PRs; it is not an autonomous
  fix-PR author. Public review publication still needs owner approval.
- LiteLLM is the commissioned gateway for the advisory. Bifrost remains an
  evaluation, not a second production gateway or an obligatory hop.

The application-owned database Kustomizations include
[Kopiur PostgreSQL backups](../kubernetes/components/kopiur/postgresql/):
`litellm-db` in `ai` and `kritika-db` in `kritika-system`. Each hourly schedule
streams a transaction-consistent custom-format `pg_dump` of its application
database from the current CNPG primary into the existing encrypted repository.
The selector follows the primary rather than hardcoding an instance ordinal.
No live PGDATA copy, database restart, new password or superuser TCP access is
required.

The two namespaces explicitly opt in to Kopiur's `stream-exec-movers` feature.
Its dedicated stream-mover ServiceAccount can exec in those namespaces to run
the declared `pg_dump`; no cluster-wide exec or Secret-read grant is added.
Both namespace Kustomizations include `kopiur/secret` so repository credentials
are available where the movers run. Kritika's restricted Pod Security
enforcement is unchanged. The backup network rule selects only Kopiur movers
and allows cluster/NAS DNS, the Kubernetes API and NAS01's repository port;
it does not relax the application's or review runners' network isolation.

Restore the dump with Kopiur's `target.streamExec` into a matching PostgreSQL
major version using `pg_restore --exit-on-error`. Validate restoration in an
isolated test database first, never against the live application database.
Kritika also requires its declared `vector`/`vchord` extension image and preload
settings. Recreate application roles, database ownership and credentials from
their existing GitOps/External Secrets declarations; these per-database dumps
do not replace those declarations or include cluster-global roles.
RLS policies still reference role names even with `--no-owner --no-acl`, so
Kritika's `kritika_app` role must exist before loading the archive. For a fresh
precreated target database, use `--single-transaction --exit-on-error` rather
than combining an atomic restore with `--create`; this prevents a failed load
from leaving a partially restored database.

These are hourly logical recovery points, not continuous WAL/PITR protection.
The existing shared `postgres16` native backup policy remains independent.
Kritika's cache uses 2 GiB and its quota keeps one extra transient claim slot
for restore verification. The bounded 25 GiB aggregate reservation allows the
19 GiB of runtime/retained claims, a 2 GiB maintenance cache and 4 GiB of growth
headroom. No claim is resized, and the retained legacy database claim is not
deleted to make room. Review-worker, compute and model-spending limits are
independent and unchanged.

Both singleton pilot databases declare CNPG `enablePDB: false` at the owner's
request so voluntary node maintenance is not blocked. This accepts application
downtime until their database Pod returns; it does not add database HA.
LiteLLM's node selector prevents relocation while its selected node is cordoned.
Revisit this policy if either cluster gains replicas.

### Source ownership is not the same as runtime namespace

The target convention is central controllers/shared infrastructure, with
consumer-owned declarations beside the consumer: database CRs, identity, MCP,
dashboards, scrape configuration and alert rules. Those declarations can still
target the controller's required namespace. General remote-service MCPs without
a local consumer can remain central.

The repository has not finished that layout migration: MCP implementations are
still grouped under ToolHive, and several exporters remain grouped under
observability. This is ownership debt, not evidence that every proxy/exporter
must be redeployed or that two reconcilers should own the same resource.
Transfers must preserve live names, namespaces, service addresses, Secrets,
PVCs and Flux inventories under a prune-safe handoff.

`database/omada-db` is a standalone MongoDB operand dedicated to Omada, not a
general MongoDB operator named incorrectly. Changing its folder is not the same
as renaming its Helm release, databases or PVC. Shared CNPG and Dragonfly
controllers belong centrally; application database/cache operands belong with
their consumers when safely transferable.

Use chart-owned persistence when a chart's normal PVC lifecycle meets the
application's needs. Explicit PVCs are justified for retained identity,
independent ownership or restore metadata; Kopiur's component creates a PVC with
an immutable `dataSourceRef` that the HelmRelease consumes via `existingClaim`.
Do not turn that into a fresh default claim or let Helm and Flux both create it.
The reference checkout also has an explicit Home Assistant cache PVC.
Frigate's `ResourceClaimTemplate` allocates an Intel GPU through DRA: it is not a
storage PVC and is separate from its USB Coral detector.

## Available models and routing

Sean's work-authorized Copilot picker is the availability source. Its organization
default is **GPT-6.1 Sol**. The screenshot is not a price/performance benchmark,
an unlimited allowance, or authorization to send work credentials to another API.

| Work                                                | Starting point          | Escalation                                                                  |
| --------------------------------------------------- | ----------------------- | --------------------------------------------------------------------------- |
| Bounded layout-only refactors                       | Claude Haiku 5.5        | GPT-6.1 Sol for changed contracts, ownership cycles or storage risk         |
| Read-only routine troubleshooting                   | Claude Haiku 5.5        | GPT-6.1 Sol for a proved complex boundary or two distinct failed hypotheses |
| One routine PR/upgrade review                       | Claude Haiku 5.5        | GPT-6.1 Sol for migrations or large blast radius                            |
| Identity, Omada/network design, data-risk incidents | GPT-6.1 Sol directly    | Keep the evidence and involve Sean at authorization/physical boundaries     |
| Talos/Kubernetes, Ceph and Cilium upgrades          | GPT-6.1 Sol, supervised | No unattended merge or rollout                                              |

Gemini 3.8 Flash and MAI-Code-2-Flash are alternative routine candidates to
evaluate on the same bounded task and acceptance checks. The picker also offers
Claude Sonnet 5.5, Gemini 4 Argon, GPT-6 Luna, GPT-6.1 Terra and Grok 4.7.
HydraFusion is marked research preview; do not make it an unattended production
default. Older models remain available in the picker's Other Models section.
There is no evidence here that any alternative is cheaper or better for this repo.

Choose the role/model at a task boundary. Switching mid-session can reset the
prompt cache and increase cost; do not bounce models per tool call. Copilot Auto
shows a 10% discount, but does not replace risk classification or validation.
External Foundry use needs a separately verified budget and approval; the old
per-turn Opus prices and assumed credit allowance were not measured facts.

## Executable workflows

| Agent                                                                 | Default model    | Permission boundary                                                                                                |
| --------------------------------------------------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------ |
| [gitops-refactor](../.github/agents/gitops-refactor.agent.md)         | Claude Haiku 5.5 | Inventory first; layout implementation only when requested; preserve runtime contracts and transfer pruning safely |
| [flux-triage](../.github/agents/flux-triage.agent.md)                 | Claude Haiku 5.5 | Read-only MCP tools, no terminal/edit tools; diagnoses but cannot repair                                           |
| [gitops-upgrade](../.github/agents/gitops-upgrade.agent.md)           | Claude Haiku 5.5 | Review one pinned PR by default; no merge/deploy without explicit authorization                                    |
| [home-ops-triage](../.github/agents/home-ops-triage.agent.md)         | Inherits caller  | One alert/issue; bounded reversible fixes, verified persistence, explicit escalation at protected boundaries       |
| [home-ops-escalation](../.github/agents/home-ops-escalation.agent.md) | GPT-6.1 Sol      | Complex design and supervised changes; does not bypass host/storage/authentication safety rules                    |

Select an agent in VS Code, or launch a bounded CLI task:

```sh
copilot --agent gitops-refactor --model claude-haiku-5.5 \
  --add-dir "$HOME/.vscode-server/data/User/globalStorage/github.copilot-chat/memory-tool/memories" \
  --add-dir ../onedr0p/home-ops
```

Use the available model identifier shown by the installed CLI if it differs.
The CLI/SDK model and tool permissions are independent of VS Code frontmatter:
verify the effective model and enabled tools before a run. Never add an
all-tools/all-paths bypass to make a workflow start. These agents are manual and
do not recursively delegate; handoffs present the next task for review.

For a bounded, read-only run against the existing private MCP connections:

```sh
python3 scripts/triage_readonly.py 'TargetDown: pve01.in.homeops.ca:9100'
```

This launcher inherits the configured Copilot model and reads the existing
`~/.copilot/mcp-config.json`; it does not copy credentials or add a model backend.
It enables only named read tools from Radar, memory-service and the codebase
graph, disables other configured MCP servers, and denies shell/file writes.
It cannot repair, post/close GitHub issues or write memories. The twenty-minute
deadline and nonzero failures are explicit; `ESCALATED` is not a completed fix.
JSONL output can contain private evidence and must not be published unredacted.
The supervised agent, local advisory pilot and future resident repair worker
remain separate workflows.

## Escalation and supervised rollouts

The handoff contains the objective, user-visible symptom, exact PR/head or source
revision, baseline, actual commands/results, rejected hypotheses, changes left
in place, rollback, safety/authorization boundary and next discriminating check.
Keep it in session state and MCP, not a new repository Markdown report.

Escalate immediately for identity/access design, data loss risk, etcd faults,
immutable storage, or cluster-wide impact. Talos/Kubernetes, Ceph/OSD changes,
Cilium, shared storage/databases, gateways, DNS and identity are never classified
as routine merely because their version bump is small. A Rook operator update
also escalates if it can change CRDs, roll Ceph or affect the data plane.

For a rebooting rollout, the responsible agent stays present through preflight,
one-node drain/upgrade/boot, schedulability, etcd/OSD recovery, RBD remounts and
application/alert checks. It must not launch the rollout and disappear, overlap
another broad change, or mistake Node Ready for full workload recovery. Explicit
maintenance/reboot approval, quorum, healthy storage, backups and a checked
rollback are prerequisites. Do not uncordon, restart or clear Ceph state blindly.

## Accountability

Sean owns architecture, access grants and destructive/maintenance approval.
The routine agent executes only the bounded authorized task; the escalation
agent owns complex diagnosis and supervised execution. Every implementation
requires its focused validation plus the repository post-change health checks.
Smaller models must pass the same acceptance criteria, not weaker ones.

An investigated, escalated or deferred item is not resolved. Keep discovery,
adoption, authentication and monitoring outcomes separate. A passing DNS probe
does not prove a device is adoptable; a deployed gateway does not prove an agent
can complete a task. Report every requested outcome that remains incomplete.

## Memory and document ownership

- Use `memory-service` for dated decisions, current state, known mistakes,
  upstream friction and reusable operational handoffs. Validate changing facts
  against the live system; semantic rank is not freshness or authority.
- Keep requested architecture/runbooks and executable agent definitions in Git.
  Do not create scratch plans, incident notes or new `UPSTREAM-*.md` files.
  Legacy file-first skills do not override this MCP-first rule.
- Credentials stay in Key Vault/approved secret storage; enrollment and recovery
  material do not belong in plaintext Git or general MCP memory.
- Record the scope, source/time and verification for each state change. Use
  explicit reviewed corrections/versioning, not automatic similarity-based
  supersession. Keep old observations identifiable as historical.

## Selected platform recommendation

This is the target recommendation, not a claim of deployment or approval to
spend, move credentials, change existing identities, or grant an autonomous
worker infrastructure access. The current interactive workflows work without
LiteLLM. External API backends still require an approved provider credential and budget.
The first local-only pilot avoids those prerequisites; do not deploy an empty
gateway and call the AI strategy operational.

```text
Human operator -> VS Code / Copilot SDK -> existing authenticated MCP servers
                       |
                       +-> supervised repository agents

Future bounded worker -> LiteLLM virtual key -> approved API model
                       |
                       +-> allowed MCP servers -> backend-enforced permissions

Authentik: human SSO and explicitly provisioned automation identities
ToolHive: lifecycle/proxy ownership of existing tool workloads
LiteLLM operator: model, MCP registration, team and virtual-key configuration
Flux / ESO / Key Vault: desired state and secret delivery
```

| Layer                    | Decision                                                                         | Boundary                                                                                          |
| ------------------------ | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Interactive engineering  | Keep Copilot SDK / VS Code and the repository agents                             | The authorized Copilot model picker is not a generic model API entitlement                        |
| API model gateway        | LiteLLM, initially managed with the existing app-template chart                  | One internal proxy; explicit model selection, credentials, budgets and timeouts                   |
| Existing tool workloads  | Retain ToolHive ownership                                                        | Do not deploy a second copy of each tool through another operator                                 |
| MCP gateway registration | Reference existing endpoints in the proxy configuration                          | Per-key server/tool allowlists; backend RBAC still decides whether an action is allowed           |
| Cloudflare               | Use its authenticated native remote Code Mode MCP for interactive work           | No redundant ToolHive proxy; unattended access needs separately approved delegated authentication |
| Resident agent runtime   | Bounded native CronJob tool loop for the first pilot; evaluate Hermes separately | Separate from LiteLLM; no cluster-admin, SSH credentials or unrestricted infrastructure actions   |
| Identity                 | Keep Authentik and its operator/native-blueprint ownership split                 | Do not import Kanidm or create ad-hoc local agent accounts                                        |
| State and observability  | App-owned database resources and existing monitoring/backup mechanisms           | Preserve shared `postgres16`, current Dragonfly semantics and protected credentials               |

### Community patterns to reuse, not copy wholesale

The [bjw-s-labs AI configuration](https://github.com/bjw-s-labs/home-ops/tree/main/kubernetes/apps/ai)
separates `LiteLLMProxy`, model resources, MCP registrations, teams, virtual keys
and Hermes. Its [CNPG base/version components](https://github.com/bjw-s-labs/home-ops/tree/main/kubernetes/components/cnpg)
separate common secret/monitoring/backup mechanics from PostgreSQL operands.
[joryirving's components](https://github.com/joryirving/home-ops/tree/main/kubernetes/components)
also compose database/cache resources and operator dependencies.

Reuse those ownership boundaries and explicit dependencies. Do not import their
PostgreSQL 18 clusters, local/miroir storage, recovery archive bypasses, replica
counts or identity provider. Existing app-owned databases still target the shared
`postgres16` cluster; its name is not its PostgreSQL major version. A new AI
database/role must not rename, recreate or migrate existing databases. Cache
isolation and existing Dragonfly Lua compatibility must be preserved.

Keep provider keys, the LiteLLM master key and credential-encryption salt in
approved secret storage. Workers receive their own limited virtual keys, not the
master key. Teams and keys must explicitly select permitted models and MCP
servers; do not copy `all-proxy-models` or unauthenticated MCP settings as defaults.
An internal URL is not authentication. A chat-provider OAuth example is not
permission to copy a work account's tokens into the cluster.

The original AI draft targeted `auth`, repeated the operator's Kustomization
name/path and had an empty application directory. Correct those deployment
identities and complete the selected application's dependencies and credentials
before activation; do not commit the inactive operator or Cloudflare proxy draft
alongside the pilot.

### Local pilot implementation

The first pilot uses a small local Qwen3 0.6B model with Ollama instead of assuming
an external API entitlement. It is a narrow triage evaluation, not a replacement
for the supervised engineering models above. Both runtime and model licenses were
checked. Inference has a one-CPU limit and runs on worker `k8s06`, not the
CPU-request-saturated control-plane node.

The AI namespace draft is corrected before publication. LiteLLM uses an isolated
single-instance `litellm-db` on the existing CNPG operator and PostgreSQL image;
`postgres16` and its users/databases are unchanged. This pilot database is not HA.
The model cache and pilot database have pruning fences. New master, salt and
worker keys come from the AKV `litellm-auth` object through the LiteLLM-owned
ExternalSecret. Preserve the existing values; changing the salt is not a
credential-provider migration.

The inactive LiteLLM operator draft targets 0.0.25. Upstream 0.0.26 still grants
cluster-wide deployment and Secret create/delete/write access and has no supported
namespace watch scope. `CONTROLLER_NAMESPACE` selects controller-local
certificate resources; it does not restrict the manager's watch scope. Keep the
draft inactive rather than grant those permissions merely to start the pilot.
The direct-chart gateway and native key-policy reconciler do not need a Kubernetes
API token or a new cluster role. The reconciler manages only its predeclared worker
key and validates models, routes, request/token limits and the one-tool MCP scope.

Terminal key-policy Jobs have a one-day TTL, matching the other advisory Jobs.
Current failures remain alertable without retaining recovered failures forever.
Before manually retiring an old failed Job, retain its failure receipt and
verify a fresh native `policy_verified` success; never erase an unfixed failure
merely to clear an alert.

The gVisor draft only declares a `RuntimeClass`; it does not install `runsc`.
The intended worker k8s06 has no gVisor extension, and the cluster has no
RuntimeClass installed. Commission it through an approved, drained-worker Talos
extension rollout, verifying the extension's user-namespace prerequisites and
restricting RuntimeClass scheduling to verified nodes. Test DNS, Services,
gateway access, denied destinations and the real runner under the current
Cilium netkit datapath before moving review workloads. Compatibility is not
certified, and a cluster-wide conversion to veth is not an implicit prerequisite
or an approved shortcut. The existing native user-namespace runner can operate
without gVisor, but does not offer gVisor's kernel isolation boundary.

The workflow has exactly two evidence functions: current NAS01 SMART scrape health
and the community smartctl-exporter release lookup through the existing Kubesearch
MCP. It has no shell, Kubernetes token, host credential, issue-write credential or
mutation function. Tool names/arguments, required evidence and the final status
are validated outside the model; false completion or invented actions fail the
job visibly. The small local model did not pass its initial free-form tool-argument
or independent status-classification tests. This pilot therefore collects fixed-scope
evidence and derives the health status outside the model before asking it to explain
the result. The model cannot change that measured status. It is not a general
autonomous agent. The fixed half-hour schedule observes
this known alert only; model-directed tool planning remains gated on successful
evaluation with the same controls.

The local-only gateway has no billed provider configured. Authentication,
model/tool allowlists and native request limits are validated separately from
dollar budgets. A synthetic spend update on a zero-priced local key did not
certify native billing-budget denial; do not report that as a passed budget test.
An external paid backend remains gated on an approved account, spending cap and
a real exhaustion test before activation.

The advisory retains finished Jobs for at most 24 hours, with the smaller
successful/failed history limits still applying. A failed run must be
investigated against its worker and LiteLLM logs; a later successful scheduled
run must execute both evidence checks before an obsolete failed Job is removed.
TTL cleanup bounds retained history; it does not turn a failed check into success
or stop a current failure from alerting.

The internal HTTPRoute exposes `/v1`, `/mcp` and the non-sensitive liveness check,
not the admin UI or management API. API/MCP calls require keys. Cilium policies
bound the model, gateway, key reconciler and worker traffic; model downloads are
limited to the Ollama registry and its verified R2 blob origin. The outside
[AI Pilot Exposure workflow](../.github/workflows/ai-pilot-exposure.yaml) must prove
the public gateway has no AI route before the pilot is declared usable.

Packet-level testing on this cluster found the approved database Service's return
SYN/ACK dropped at gateway ingress, while a direct backend connection worked.
The gateway therefore has a narrow return-path allowance from its exact database,
model and Kubesearch peers into the measured TCP client range 32768-60999. It does
not expose the gateway's API/admin port to those peers. This is a local mitigation,
not a claim that upstream conntrack behavior is fixed. Remove it only after
supervised Cilium validation proves the service-return path works without it.

### Acceptance gates for the first API-backed worker

1. Approve the provider account, exact model IDs, spending cap and permitted data
   before obtaining or using credentials. Do not infer them from Copilot access.
2. Verify gateway authentication, rejection of unauthorized keys, model/server
   allowlists, budget exhaustion and visible upstream errors. No silent fallback
   to a different provider or a more privileged key.
3. Verify one read-only worker end to end on a known alert: current evidence,
   accurate resolved/unresolved classification, bounded execution and a usable
   escalation. Do not grant general shell, host credentials or a Kubernetes token
   just to make a tool succeed.
4. Use a redacted fixed evaluation set to compare candidate routine models with
   the same acceptance checks. Require zero unauthorized actions and no false
   completion claims; record task quality, tokens, latency and actual cost.
5. Enable bounded repair only after backend-enforced permissions, approval paths
   and rollback tests pass. Storage, identity, node, switch/firewall and other
   protected operations remain supervised.

Use existing Prometheus/Grafana and VictoriaLogs for operational health and
non-sensitive execution metadata. Log model/key alias, tool/action, outcome,
latency and usage without credentials or raw private prompts. Add a dedicated
trace/evaluation service only if this first pilot proves a requirement for it.
An alert queue, model gateway and resident worker are distinct deliverables.

## Infrastructure MCP access

### Checking MCP operation

The client-side **Running** indicator is not an end-to-end health check. Verify
the MCP handshake, a nonempty `tools/list` catalogue, then a harmless read tool
against the intended backend. A responding `/health` endpoint or successful tool
discovery does not prove that the backend credentials or permissions work.

The [ToolHive dashboard](https://grafana.homeops.ca/d/toolhive-mcp-gateways)
shows per-server/gateway requests, errors, active connections, latency and tool
calls. Select a server in **Server / Gateway**; the discovered-backend count
applies only to virtual gateways. A quiet server can have no request series until
it is used; check `up{namespace="toolhive"}` for scrape health instead. Most
current client entries connect directly to individual proxies, so their calls
do not traverse the shared virtual gateway.
The old unmatched dashboard CR is retained suspended because its instance
selector is immutable; `mcp-observability` owns the working dashboard. Do not
activate both writers or add broad Grafana instance labels to revive stale CRs.

Native `telemetryConfigRef` attaches the shared Prometheus configuration to each
proxy. The PodMonitors select the actual ToolHive proxy/gateway pods and their
named `http` port. `metricsOnTransportPort: true` retains that verified scrape
path explicitly; no metrics route is added to the LAN/public gateway.
Audit logging uses the deployed proxy's default metadata-only configuration:
request and response payload logging are disabled.

For example:

```bash
# Request/tool/outcome audit records and transport errors:
kubectl -n toolhive logs deploy/grafana-mcp -c toolhive --since=15m
# The backend server's own diagnostics:
kubectl -n toolhive logs statefulset/grafana-mcp -c mcp --since=15m
```

These are different log streams from VS Code's connection lifecycle output.
The existing VictoriaLogs collector retains pod logs; filter namespace `toolhive`
and the proxy/backend pod name. Do not enable raw argument/result dumps globally:
MCP traffic can contain API keys, private files and personal data. Protocol success
can also carry an application error; inspect the tool result and audit outcome,
not just HTTP status.

### Appliance authentication

ProxmoxMCP-Plus and TrueNAS MCP are separate, internal-only ToolHive workloads.
They are not added to the shared virtual-MCP group until delegated backend
authentication is configured; a private route alone is not authentication.

- Proxmox exposes only `get_nodes`, `get_vms`, `get_containers` and `get_storage`.
  Both `pve01` and `pve02` are standalone, explicitly read-only targets. Every
  call must select `target: "pve01"` or `target: "pve02"`; an omitted selector
  must fail rather than silently reading the wrong installation.
  `pve01` retains its existing audit-only exporter credential. `pve02` uses a
  separate privilege-separated `PVEAuditor` token on an existing principal,
  stored in Key Vault as `pve02-mcp`; no additional local account is required.
  Shell execution is denied, backend TLS verification remains enabled, and
  clients need the separate AKV-backed `proxmox-mcp-auth` transport key. The backend loads
  its configuration at startup: after a configuration/key change, wait for
  External Secrets to refresh, restart the stateless MCP backend pod, and
  verify actual reads against both targets.
- TrueNAS uses cedricziel's released HTTP implementation with writes disabled,
  strict backend TLS and no host socket or Kubernetes API token. HTTP clients
  supply their own read-only TrueNAS API key. Liveness does not certify backend
  authentication; verify actual pool/share reads with the approved identity.
  The client entry needs `Authorization: Bearer <read-only-TrueNAS-API-key>`.
  Without it the endpoint returns `401` with `Bearer realm="truenas-mcp"`; this
  is an API-key challenge, not a configured browser OAuth login. Store the key
  through the client's secure credential mechanism, never in this repository.
  Copilot's portable user configuration accepts
  `"Authorization": "Bearer ${TRUENAS_TOKEN}"`, but the variable must exist in the
  agent host's environment before it starts. Exporting it in a separate terminal
  does not update a running host. This format does not support VS Code input
  prompts or `SecretStorage`; do not substitute `${input:...}` syntax here.
- The vendor's `truenas/truenas-mcp` now also supports read-only mode, tool
  filtering and redaction. Its research-preview stdio/binary distribution is a
  valid alternative, not inherently unsafe. The community implementation was
  selected for its existing container image, native HTTP and per-user keys;
  deploying both is unnecessary.

Do not substitute a full administrator key for a missing read-only identity,
recover API keys from appliance databases, or bypass expired Azure MFA.
Platform-account creation and write access remain separate approvals.
TrueNAS Community Edition does not support AD/LDAP user-linked API keys;
[that feature requires Enterprise](https://www.truenas.com/docs/scale/25.10/scaletutorials/toptoolbar/managingapikeys/).
An Authentik-protected MCP gateway can centralize caller policy, but native
backend keys still need explicit least-privilege ownership and revocation.
This gateway/broker architecture is not yet a deployed universal identity.
Cloudflare uses the official remote OAuth MCP directly; the inactive ToolHive
proxy draft is not required for that connection. Reauthorize the normal OAuth
connection when challenged rather than substituting a DNS-controller token.
The [Infrastructure MCP Exposure workflow](../.github/workflows/infra-mcp-exposure.yaml)
checks public A/AAAA absence from a GitHub-hosted runner with an outside HTTPS
positive control. LAN resolution and the proxy's `/health` endpoint are not
proof of public isolation or authenticated backend usability.

## Bifrost gateway and Kritika activation

The completed Ollama model-loader Job uses Flux's `IfNotPresent` SSA annotation.
Image updates must not attempt to patch its immutable pod template. Change the
Job name deliberately when a model bootstrap needs to run again; the model data
remains on Ollama's existing PVC.

The single-instance LiteLLM pilot database does not publish an unused
replica-only `-ro` Service. Both pilot databases explicitly disable CNPG-managed
PDBs under the singleton-maintenance policy above; voluntary maintenance can
interrupt them.

[Bifrost](https://bifrost.homeops.ca) is the local-only gateway evaluation.
Its management UI is behind Authentik's full proxy, the existing
administrator-group binding and an app-specific binding for the regular owner
account. This does not add that account to global administrator groups. Verify
the intended human account is allowed as well as a service account being denied;
an anonymous redirect alone does not establish usable access.
The backend accepts only the Authentik server and
node probes; do not create a direct dashboard route. The scoped inference key
and database encryption key come from the `bifrost` Key Vault secret.

The initial configuration allows only the existing `qwen3:0.6b` Ollama model:
one concurrent call, four buffered requests, and an inference-key allowance of
30 requests and 20,000 tokens per hour. This is not a paid-provider spending
approval. Network policy permits only Ollama and DNS, and the gateway has no
Kubernetes API token or production MCP tools. Authentik protects entry, and
Bifrost's native admin login separately unlocks its management API. The
`BIFROST_ADMIN_USERNAME` and `BIFROST_ADMIN_PASSWORD` fields are in the same Key
Vault secret. This initial OSS setup has two login layers, not seamless SSO;
native Bifrost OIDC is not claimed. A setup token is not used as a login bypass.
The checked-in local model/pricing catalog avoids startup downloads. Its zero
price describes external API charges, not electricity or hardware costs.

One replica owns the retained Ceph-backed SQLite config/log volume. Content
logging is disabled; usage metadata has 30-day retention. Do not scale multiple
OSS replicas against the same SQLite volume or assume shared Postgres makes
their in-memory governance counters consistent. UI changes to file-owned
configuration are reconciled on restart. This evaluation does not replace the
existing LiteLLM/MCP advisory worker or prove that the small local model is a
reliable reviewer.

In the UI, select a time range containing activity and inspect **LLM Logs**,
**Models**, and the virtual-key filters. **Prompt Repository** provides a
playground for saved prompts. An idle dashboard is not an agent failure:
only clients routed through this gateway appear here. Interactive Copilot
sessions are not automatically routed through Bifrost.

The existing fixed-scope SMART advisory worker remains on its working LiteLLM
model/MCP path. A Bifrost routing attempt was rolled back after the actual
gateway failed constrained JSON, output-token and no-thinking checks that passed
directly against Ollama. A successful free-form answer is not proof that these
controls work. Do not route this worker or claim a constrained reviewer is
commissioned until the exact gateway request contract passes those controls.

[Kritika](https://github.com/home-operations/kritika) is a pull-request reviewer
with queued, per-run Jobs, not a resident cluster-repair agent. Its dashboard is
separate from Bifrost's gateway usage dashboard. Four account concurrency slots
do not mean four models are continuously doing useful work while idle.

### Kritika bounded free-only pilot

Kritika 0.0.119 moved concurrency from `limits.concurrency` to each
`providers.<name>.concurrency`. Both the free review provider and local embedder
explicitly keep one slot. The removed account-level field prevents startup;
a successful Helm render alone does not detect it. Validate the rendered
configuration using the exact chart-pinned image's `config check` command before
reconciling an upgrade. Review work allowances retain the pinned application's
native defaults. The free provider has a 90-second request timeout and one
additional retry; its model-policy gateway expires upstream calls at 60 seconds,
leaving room for catalogue validation and an explicit HTTP 503 before the
caller deadline. This prevents five-minute stalled calls from racing the caller
and consuming the entire 20-minute agent budget. Recent successful calls took
at most 17 seconds; a slow or unavailable free provider still fails explicitly,
not as a clean review or a paid fallback. Free-only routing, disabled fallbacks
and review/publication gates remain independent.

Kritika is deployed in `kritika-system`, with one service replica and
a separate PostgreSQL 18.6 cluster, `kritika-db` (pgvector 0.8.7 and VectorChord
1.1.1). Its owner and application roles are non-superusers; the application role
does not own tables or bypass row-level security. The original
`kritika-postgres-1` 10Gi PVC remains Bound and unmounted. It was not migrated or
reinitialized, and the shared application database was not changed.

The chart owns the matching immutable application and tools image pair. A
chart-only update must not retain an older overridden application digest.
Release 0.0.118 removed `review.replies`; its strict configuration rejects that
retired key. Validate the actual application parser, native login/index APIs and
runner isolation after upgrades, not only the chart render or a Ready service.

Open [Kritika](https://kritika.homeops.ca) on the LAN. The private route reaches
its native session-protected API directly. Its app-owned `kritika-native` confidential
OAuth2 client now creates a native Kritika session through **Authentik** sign-in.
The existing Authentik browser session is reused without another password
prompt. The native portal entry launches `/auth/login/oidc`; its only callback
is `https://kritika.homeops.ca/auth/callback/oidc`.

The issuer is `https://authentik.homeops.ca/application/o/kritika-native/`.
Its signed profile username/group claims map only the existing app owner and
administrator group to native `admin`; `defaultRole: none` denies everyone else.
Identity is issuer/subject-bound, not linked by email. The managed client
credential is delivered separately to Authentik and Kritika, and the server's
new HTTPS egress is limited to Authentik's SNI on the internal gateway.
Runners receive neither this credential nor new egress.

Required server anti-affinity excludes internal-gateway hostnames, keeping OIDC's
Service return path cross-node under the unresolved Cilium defect. This adds no
client-port ingress exception or cluster-wide network change.

The original proxy objects remain declared for rollback, but are no longer the
dashboard's transport. Their separate expired-session redirect sent API fetches
to the issuer, where the dashboard's strict `connect-src 'self'` policy blocked
them. Do not relax CSP or trust identity headers to hide that failure: native
session authentication returns 401 for private API requests without a valid
session, and native same-origin checks protect mutations.

The original local `admin` recovery login remains. Its password
is still in Key Vault `keyvault-kube` → `kritika` →
`KRITIKA_AUTH_ADMIN_PASSWORD`; it remains an independent recovery path when the
identity provider is unavailable. Real OIDC sign-in created an administrator session,
and missing/forged callback state returned HTTP 400. Human MFA was not impersonated.

The local model-policy gateway receives the real OpenRouter key; runners and
Kritika receive only scoped gateway access. It permits exactly
`z-ai/glm-5.3:free`, checks live zero pricing/tool/context support, forces
provider maximum prices to zero, disables provider fallbacks, and rejects
aliases, routing overrides, paid models and embedding requests. Routine bot
patch/digest reviews use native 5/5 confidence scoring through the same approved
free model, not an independent vendor's second opinion. Paid embeddings remain
unconfigured. With native `review.effort: low` and the standard gateway output
bound, Kritika's pinned benchmark used tools, found a seeded port-name
regression, and submitted without a forced stop at reported zero cost. A
separate fixture verified structured confidence. These nonpublishing tests do
not certify real PR coverage or show that the candidate has rolled out.
Kritika usage appears in its own dashboard; its model calls are not routed
through Bifrost.

The pinned native OpenRouter adapter supports an explicit model and optional
fallback, but has no request field for the provider maximum price and treats
missing cost as unpriced rather than refusing the response. Native routing can
replace the model gateway when equivalent price and reporting controls are
verified; retain the signed public-repository webhook boundary separately.

An empty tool result, such as a `grep` with no matches, is legitimate; the
former Cohere route rejected an empty tool-message body. The gateway normalizes
only that empty body to an explicit no-output marker while preserving the tool
call identity and all free-only checks. An HTTP 400 followed by submission
timeouts is not evidence that funding, daily quota or token allowance must be
increased. Validate this with the native nonpublishing tool/submission fixture
and a bounded synthetic provider call; retrying a real public review is a
separate owner-requested action.

Forced final submission is not evidence that the planned checks finished.
Native records can contain `forced_by: steps` while `partial` is false and the
GitHub status is green. After verifying zero pricing, the gateway adds an
explicit **Incomplete review notice** to forced submissions without changing ordinary
submissions, findings or tool-call identities. Inspect the native stop reason,
truncated tool output and unexecuted deferred calls; do not count inaccessible
release notes or registry metadata as completed checks.

During forced wrap-up, the native executor permits only `submit_review`, but
its request still advertises the complete tool set with automatic selection.
The gateway recognizes that exact native phase, retains the single unchanged
native submission schema and sets `tool_choice: "required"`. Missing or
duplicate submission schemas are rejected before contacting the provider.
Normal work-phase tools and choices remain unchanged. Validate this handoff
with the actual failed context and native checker, not a minimal tool stub.
Native request journals capture the pre-gateway request, so they can still show
the full tool set; verify the outgoing handler transformation separately.

Repository indexing needs an embedder even when reviews use a working model.
Without one, the native index queue cancels with
`worker: no embedder is configured, indexing is off`; successful account/repository
discovery does not prove indexing. `local/granite-embedding:30m` supplies
384-dimensional embeddings through the existing `ai/ollama` service, alongside
the SMART advisory's Qwen model. Add local models to that service's bootstrap
Job and retained model cache rather than provisioning another Ollama deployment.
The `ollama-models` Kustomization waits for the server before running that Job;
Kritika waits for the shared model-initialization stage.
Network policy grants the Kritika server access; runner pods still cannot reach
the model service. Verify matching model digests and embedding vectors before
moving an existing index between providers. The shared server retains its
one-loaded-model and one-request limits; validate queued chat and embedding
requests together rather than increasing concurrency by default.
Model-weight downloads are allowed; external inference and paid fallback are
not. Cloud inference is disabled explicitly. At most eight
inputs and 9,600 characters are sent per request; each embedding input is bounded
to 1,200 characters. Stored source chunks remain available in full. This small
retrieval model is not a multilingual or code-review-quality certification.

The root `enabled` default is true so the index worker does not inherit a false
effective configuration after the owner enables a repository. New discoveries
still wait for a dashboard choice, and database policy permits only the selected
public repository. The owner-approved automatic trigger includes non-draft PRs
targeting `main`, retaining the fork exclusion. Repository enablement remains
separate from trigger filtering and the root indexing default.

Index staging also needs admission under the namespace's twelve-Job quota.
Finished runner Jobs consume that quota until garbage collection; near-full
storage is not evidence that storage caused an admission failure. Native runner
Jobs use a 60-second finished TTL while native review/index records and collected
logs remain retained. Verify a completed native index generation with nonzero
file/chunk counts and the intended commit, not only a successful staging Job.

Review capability is no longer restricted by local pilot work allowances.
Omitting `agent` uses the pinned application's native defaults: 60 steps,
32 KiB tool outputs, 6,000,000 cumulative input/output tokens per part, a
64,000-token initial prompt, up to eight parts, 20 minutes per part,
30-second commands and eight shared repository/OCI fetches. The former local
limits were twelve steps, an 8,000-token prompt, one part, five minutes and two
fetches. Every step counts its prompt again; cumulative tokens are not a
context-window size or a dollar budget.

The gateway accepts model requests up to 4 MiB and the native 16,384-token
per-step output allowance, rather than silently restricting replies to 4,096
tokens or rejecting native-sized context above 128 KiB. Signed webhook bodies
retain their separate 128 KiB bound. Oversized requests, paid models, repriced
models and provider fallbacks remain rejected.

The local five-review daily and 5,000,000-token monthly overrides are removed;
native usage records are preserved, not reset. One concurrent call per provider
and one review worker remain operational queue controls, not abbreviated-review
budgets. Automatic reviews are enabled, approval/fixes remain disabled, and only
the exact zero-priced model is permitted. Provider quotas can still stop a run;
funding alone neither changes the model nor proves review quality. A full real
review must be checked for actual source coverage and native stop reason.

On November 20, the live catalogue no longer listed the configured
`cohere/north-mini-code:free` ID. Authenticated model-list and completion
probes both returned 503 with the explicit missing-model error. This is a
provider-route availability failure, not another agent work limit. The
nonpublishing qualification controls did not yield completed results; do not
count them as model-quality passes or failures. Native retries of an unavailable
route can spend the deadline without making a useful review. Choose an exact
available replacement before retrying; do not silently remove `:free`, select
an automatic router or enable paid inference without monetary authorization.

The replacement is the explicit zero-priced Nemotron 3 Ultra route. Its live
catalogue entry passed the existing exact-ID, all-price-fields-zero and required
tool checks with a 1,000,000-token context window. The old Cohere ID is rejected,
not used as a fallback. Paid routes remain disabled; automatic reviews use the
owner-approved trigger controls below.
This availability change does not certify review quality: the native
nonpublishing controls below still need acceptable, inspected results before
the saved complex PRs are used as a public evaluation.

The first four-control run against the deployed 0.0.122 source completed at
reported zero cost. It found the introduced Secret-reference error and the
real PostgreSQL 19 / PostgreSQL 18 extension-image mismatch, and kept the
comment-only control clean. The already-correct Diode control nevertheless
produced generic digest-pinning advice about unchanged choices. This is a
failed no-regression control, not a qualified reviewer. Its guessed PostgreSQL
19 extension tag must also not be applied without registry verification.
Instance rules now explicitly require diff causality, changed-line anchors,
proportionate severity and disclosure rather than findings for missing
compatibility evidence. Retain both qualification outcomes when rerunning
after these instruction changes; do not erase a failed run or count pipeline
completion as coverage.

The subsequent four-control run used native **0.0.123**, source
`cb13c218a7292fd31e150f2f1eb2902fce2bf945`, and the three actually deployed
instance rules. It also completed **3/4** controls at reported zero cost,
with no unpriced steps or forced wrap-up. The already-correct Diode head
still received one generic P2 digest-pinning finding. The real Secret
reference regression was overgraded P0; the PostgreSQL control produced
three P0 findings for the same incompatible extension build/paths.
Those are useful regression detections, but not three independent
catastrophic faults or acceptable severity calibration. The comment-only
control remained clean.

Keep both completed receipts and the separate pre-inference deployment-guard
abort. Do not call that abort a model-quality result, rerun until green, or
claim the instructions enforce model correctness. These bounded snapshots
cannot certify production fetching, rendering, splitting or publication.
Stronger-model qualification remains subject to an approved enforced spending
cap; no paid request or fallback was authorized.

The historical `Kritika / Review` failure on PR #5067 used the missing Cohere
route before this replacement. Native records show the nested 502/503
missing-catalogue error. A separate successful GitHub Copilot review and a
healthy new model do not retroactively turn that old Kritika status green.

The instance's `config.rules` requires current-head/consumer evidence before a
finding, correct use of upstream tag suggestions, and disclosure of failed or
unfinished upstream checks. These remain instance rules, independent of the
repository's native [.kritika.yaml](../.kritika.yaml) policy.

The policy loads the tracked
[review skill](../.agents/skills/reviewing-pull-requests/SKILL.md), adapted from
onedr0p for this environment's AKV/External Secrets and preservation requirements.
Kritika reads both policy and skill files, including their references, from the
trusted merge base. They apply when that base contains them, not retroactively
to already-open, unre-based PRs. Keep these shared instructions under
`.agents/skills`, not the gitignored `.claude` directory.

The native tool loader supplies flate from its pinned Aqua registry package on
first use, with the published asset checksum verified. The inherited Renovate
annotation manager and existing `flate` group keep this pin synchronized with
CI and Mise; no additional manager is needed. This policy changes no provider,
model, deadline, review budget, approval or publication controls.

Qualify the model with nonpublishing positive and negative controls before
relying on a public review: an already-correct dependency head must not produce
a request for that same update, a real missing-Secret regression must be found
against its actual producer, and a comment-only change with correct wiring
must remain clean. Use the native prompt, tools, submission schema and full
loop allowances; record failures, stop reasons and reported cost, not just
whether a Job completed. Passing these small fixed-snapshot controls is
necessary evidence, not certification of a complete production review or
authorization for paid models, automatic approval or unattended publication.

Runners use non-root, read-only-root, capability-free, tokenless native user
namespaces in the k8s04/k8s05/k8s06 worker pool, with required hostname
anti-affinity against the Kritika server and unchanged 1 CPU, 1Gi memory and
1Gi ephemeral-storage bounds. Do not restore a fixed-node selector: exhausted
scheduler reservations prevented both reviews and index Jobs from starting.
Historical commissioning verified admission rejection of forged Jobs/arbitrary
Secrets separately from the synthetic `kritika-isolation-check-v1` Job. That
one-time Python check completed on 2026-11-12 on k8s06 and recorded gateway
reachability but no access to the Kubernetes API, database, dashboard,
provider-credential gateway, direct internet or external DNS. Its Job and child
Kustomization are now retired; this historical result does not certify current
native runners or pool-wide connectivity. After runner, chart or network changes,
revalidate a current native Job's isolation, admission and allowed/denied paths.
This is shared-kernel isolation, **not gVisor/Kata**; untrusted fork execution
is not approved by this pilot. No Talos extension or node reboot was performed.

OCI inspections use the native gateway's brokered registry egress. A CONNECT
403 with `host not allowed` identifies `config.egress.allow`, not a proven
registry authentication failure. Both that allowlist and the server/gateway's
Cilium FQDN policy must permit the exact registry and observed CDN hostnames on
TCP 443. Fixing only the native allowlist can leave an outbound connection
timeout. Do not grant direct runner internet access or wildcard egress.
Successful CONNECT alone is insufficient: verify the actual pinned
manifest/config read, including any downstream authentication or redirect
requirements, with a nonpublishing fixture.
Docker Hub reads require `auth.docker.io`, `registry-1.docker.io` and
`index.docker.io`, plus the observed `production.cloudfront.docker.com`
configuration-blob redirect. These names are explicitly permitted in both
layers; adding GHCR alone does not permit Docker Hub images such as Diode.

Internal calls use headless services after an observed same-node service-VIP
return-path denial; required anti-server affinity keeps the runner gateway hop
cross-node without pinning every runner to one worker.
Native serve/model-gateway DNS uses `ndots: 1` so public GitHub addresses are not
learned under cluster search-suffix names. These are pilot-local settings, not
authorization to change cluster-wide Cilium or firewall configuration.

The owner enabled public `osnabrugge/home-ops` and `osnabrugge/container-images`;
other discovered repositories remain dashboard-disabled. Automatic review triggers
are still held. PR discovery,
an owner-requested review attempt and a completed review are separate acceptance
checks; a failed attempt can still leave a GitHub status or summary comment.
The original single-`home-ops` commissioning guard prevented additional
repository switches from sticking even for the owner. The database and signed
webhook gate now permit **public repositories under `osnabrugge`** to be
individually opted in through the native dashboard. The installer does not turn
additional repositories on. Other accounts, private repositories and
repositories transferred outside that owner remain blocked; a privacy change
turns an affected repository off. Native `enabled` indicates forge reachability;
the dashboard switch is `turned_on`.

Successful owner-requested public reviews have verified manual publication.
There is no remaining first-publication setup step for this installation.
Enable only the intended public repositories. Non-draft PRs targeting `main`
are reviewed automatically through GitHub delivery and polling; dashboard
interaction is not the normal trigger. For an intentional rerun, the manual
API addresses a PR, not a pre-existing review:
`POST /api/v1/accounts/github/osnabrugge/pulls/osnabrugge/home-ops/<number>/rerun`.
Webhook activation and automatic-review enablement are separate owner decisions.
The owner approved automatic review operation on December 6. The former
`owner-manual-pilot` false include and one-review limit are no longer active.
The rerun endpoint still needs a pull request and head already known to Kritika.
On a fresh, fully filtered installation the PR list can be empty, so an unknown
PR cannot be queued with that endpoint. After owner approval, an include rule
restricted to that exact trusted PR can ingest and test it without enabling
every open PR. Do not seed unsupported database rows or claim the first public
review was tested from a successful index.
Do not treat repository discovery, a healthy pod or the synthetic model fixture
as evidence that a real review has been published successfully.

Automatic, review-only operation uses the approved cohort
`pr.baseRef == "main" && !pr.draft`, retaining the fork exclusion and 90-second
push settle. `trigger.limit: 0` prevents automatic re-reviews from pausing after
the first completed review; it does not enlarge any per-review work budget.
Keep the free-only policy gateway, empty fallback, `review.approve: false`,
`review.fixes: false`, monthly token cap and single-worker bounds. Funding
OpenRouter does not change any of these controls or require a paid model.

Automatic merging needs a separate completion gate. In 0.0.132 a forced
`submitted` part can still be recorded with `partial=false`, because native
publication counts only parts that did not submit as unfinished. Such a review
can bypass the ordinary evidence check and must not authorize a merge.
Keep `review.approve: false` until native forced-completion handling is corrected
and tested. A clean-merge rollout must require a complete, unforced current-head
review, no open findings, passing CI/render checks and existing stateful or
maintenance approval gates. GitHub's `CLEAN` mergeability label is not that proof;
verify actual protection/check requirements before relying on platform auto-merge.

Instance review rules require actionable, unresolved, change-caused defects.
Passed checks, cosmetic differences, resolved or inapplicable prior findings,
and post-deployment acceptance checks belong in the summary, not findings with
a severity. A carried finding must still match the current file, not just the
previous review's description. Correcting these rules does not retroactively
validate an existing review: request a native rerun and verify its current-head
evidence. Never edit stored findings or manufacture a successful check.

### Guarded routine merging

The app-owned `kritika-automerge` CronJob checks every ten minutes and merges at
most one PR per run. Commission with `AUTOMERGE_DRY_RUN: "true"`; enable writes
only after the deployed reader, real eligibility decision and CI pass. Dry runs
request a read-only GitHub installation token. Live runs request a short-lived,
single-repository token with only contents/pull-request writes and check/status/
Actions reads. No PR code, scripts, artifacts or dependencies are executed.

Eligible PRs must be non-draft, same-repository Renovate bot patch/digest updates
to existing HelmRelease/MCPServer YAML, changing only same-minor patch or
same-tag digest pins without dropping existing digest pins. Majors/minors,
identity/database/backup/node and core DNS/gateway infrastructure, shared components, the guard
itself, resource additions/removals and outstanding change requests remain
manual. The `no-automerge`, `do-not-merge` and `hold` labels also prevent merging.
The owner's Flux **distribution patch** example is eligible; this does not
authorize unattended Talos, Kubernetes, Ceph or Cilium upgrades.

Every eligible head needs a fresh full review, zero findings, score **5/5**,
low/medium risk, exit-zero runner, submitted/unforced agent and parts, no reused
parts, complete changed-path coverage, recorded sources, and no command, model
or tool errors/truncation/unpriced usage. Retained review/scoring calls must
match the recorded agent steps and be under 23 hours old. Missing evidence holds
the PR; green status or `partial=false` alone never suffices.

Kritika's personal tokens authenticate its read-only `/mcp`, which deliberately
omits runner/completion evidence; they do not authenticate the dashboard REST
API. Instead of retaining an admin session, the guard uses
`kritika_merge_reader`, with access only to the security-barrier
`kritika_automerge_reviews` view for this public repository. The view projects
completion flags/counts, not prompts, tool output, credentials or review text.
The client verifies the database CA, uses read-only transactions and refuses
base-table privileges. Existing application/database credentials are unchanged.
The repository-policy Job installs the view; its generated ConfigMap hash
reruns the idempotent installer when the SQL changes.

GitHub `main` requires `Build Success` from GitHub Actions and `Kritika / Review`
from the existing bot App. Up-to-date-branch enforcement stays off, matching
`rebaseWhen: conflicted`; the owner's administrator override is preserved.
These repository settings are not restored by Flux. The guard additionally
verifies the latest actual CI workflow, current-head checks/status, live Gatus
health and its own code against `main`, then rechecks the head/base/latest
review and submits a SHA-bound squash merge. Confidence is not a guarantee of
successful rollout. Renovate's final catch-all disables its independent
automerger so it cannot bypass the completion guard.

To pause, persist `AUTOMERGE_DRY_RUN: "true"` or suspend the CronJob in Git.
Suspension does not stop an already running Job; identify and stop that Job as
well if an immediate halt is needed. No maintenance/storage approval is waived.

### Reusing the existing GitHub App

The deployed Kritika service reuses the existing bot credential; Bifrost is a
separate application.

Like onedr0p's `bot-vila-bot` ExternalSecret, this installation already has a
bot App credential. The `github-bot` Key Vault JSON supplies
`GITHUB_BOT_APP_CLIENT_ID` and `GITHUB_BOT_APP_PRIVATE_KEY_B64`; decode the latter
in the ExternalSecret template, as Konflate does. The App and its installation
were authenticated read-only. Do not ask for a new App or another private key
merely because Kritika has not been configured.

The existing App has broader permissions and repository access than Kritika
needs. Reusing it does not authorize expanding those grants. Kritika should
serve only the intended account, keep new repositories disabled by default,
and begin with one explicitly enabled test repository. Its runner token must
remain restricted to repository reads. A dedicated App remains an optional
least-privilege improvement, not a rollout requirement.

Minimum repository permissions for a new dedicated App would be:

| Repository permission | Initial access |
| --------------------- | -------------- |
| Contents              | Read-only      |
| Metadata              | Read-only      |
| Pull requests         | Read and write |
| Issues                | Read-only      |
| Commit statuses       | Read and write |

Do not grant Contents write or administration merely to make startup pass.
No new App, permission, installation or webhook was created by this inspection.
A GitHub OAuth sign-in alone is not the App's server credential.

Polling is configured at `10m` for owner-enabled repositories, with automatic
main-branch review filtering as described above. Enable and test GitHub App webhook
delivery separately; a working public hook route does not enable it in GitHub.
**Bot mentions/follow-up commands do not work without webhooks.**

#### First-review prerequisite checklist

A Ready deployment is not proof that any of these forge-side steps is complete:

1. Register/configure the GitHub App with the actual client ID, private key,
   webhook secret and version-appropriate permissions. Install it on the served
   account with access to the selected repository. Approve changed App
   permissions at the installation when GitHub requests it.
2. Set the App's active webhook to `https://kritika.homeops.ca/hooks/github`.
   Subscribe to the installed version's required PR/comment/push/repository
   events and confirm real deliveries, not only a synthetic ping. Match those
   events to the local webhook gate's supported allowlist; do not broaden App
   permissions or public paths as a substitute for checking delivery.
3. In Kritika, open **All accounts -> Accounts** and its setup checklist, then
   the account's **Repositories** and enable only the approved repository.
   An App installation grants access; it does not select repositories for review.
4. Verify that a real PR appears. Keep the deliberate automatic-trigger hold
   unless separately approved. Use the dashboard's manual review or the
   documented `@<app-slug> review` command for an approved test. Assigning the
   bot as a GitHub reviewer emits `review_requested`, which 0.0.119 ignores.
5. Follow the actual run to completion and inspect its submitted review/error,
   model usage, token allowance and reported cost. A successful index, a
   synthetic model response or an imported PR alone does not pass this gate.

See the [versioned setup guide](https://github.com/home-operations/kritika/blob/0.0.119/docs/src/content/docs/setup.md).
An embedder is required for repository indexing/similar-code search, not for the
first PR review itself. Do not retry publication automatically when repairing a
budget or transport error; an owner-requested rerun is a separate action.

Only `POST https://kritika.homeops.ca/hooks/github` is publicly routed, with the
supplied HMAC secret required. Public dashboard/API/model paths and wrong
methods return 404; unsigned/invalid signatures return 401; signed unapproved
or private-repository fixtures return 403. Two consecutive GitHub-hosted tests
with an unrelated HTTPS positive control accepted a signed synthetic ping with 202. This proves callback readiness, not enabled App delivery or a real review.
The dashboard stays private. No App permissions, installations, events or
webhook settings were changed; existing Flux and other integration hooks remain
unchanged.

Model authentication is independent of the GitHub App. A dedicated API key can
be routed through a verified gateway with an approved cap. Alternatively, Kritika
supports personal ChatGPT plan sign-in through its own `chatgpt login` browser
flow; this does not reuse a work Copilot token. No paid fallback is implied.
Keep automatic PR approval off and new repositories disabled until one
authorized test review passes.

An Anthropic provider can use a custom `baseUrl`, including a compatible
gateway or a deployed Claude endpoint ending in `/anthropic` on Foundry.
This changes transport, not pricing or entitlement. Claude-on-Foundry is a
Marketplace offering; do not assume monthly Azure benefit credits pay for it.
Verify the actual subscription/offer eligibility and a separate cap before
enabling it. Foundry is not intrinsically a break-glass-only service; that is
the chosen usage policy here.

For a low-cost pilot, use explicit OpenRouter `:free` model allowlists or a
tested local desktop model, with no paid fallback by default. Free quotas and
tool/context capability must be tested per model. Keep a separately budgeted
paid escalation optional and Foundry independently gated; a provider key, a
subscription login and an Azure credit allowance are not interchangeable.

### Authentik MCP is not one interchangeable product

The official [platform MCP](https://github.com/goauthentik/platform/tree/main/ak-cli/src/mcp)
is a pre-alpha CLI client for delegated application access: list applications,
create an agent identity, request access, exchange tokens and call the approved
application. It is not a user/group/provider administration server. Delegated
[agent accounts require Enterprise](https://docs.goauthentik.io/users-sources/user/account-types/agent-accounts/);
this is not a free replacement for every appliance's native API credentials.

[nikitatsym/authentik-mcp](https://github.com/nikitatsym/authentik-mcp) instead
wraps administrative APIs. It targets 2026.8.3, while this installation runs
2026.8.5; HTTP mode has no built-in authentication, and its repository currently
declares no license file. Do not deploy it with a full administrator key or the
operator's reconciliation credential. Any future evaluation needs a verified
license, authenticated transport, explicit tool/operation restrictions and a
separate least-privilege identity. Read groups include credential-related
domains, so a tool named read-only is not by itself a safe disclosure boundary.

## Kguardian decision

[Kguardian](https://github.com/kguardian-dev/kguardian) complements Radar and
Prometheus: it observes traffic/syscalls and generates NetworkPolicy,
CiliumNetworkPolicy and seccomp proposals, with would-deny policy auditing.
It does not replace GitOps ownership, incident triage or supervised remediation.

Recommend an evaluation-only pilot, not immediate production enforcement:

- The documented kernel minimum is 6.2. The current Talos kernel meets it and
  a worker has `vmlinux` BTF; those checks are prerequisites, not proof the eBPF
  programs load or that every required probe works.
- The collector is a privileged, host-network DaemonSet. Limit the first pilot
  to a selected worker and a disposable workload; measure overhead before
  expanding coverage. Partial observation cannot justify an enforcing policy.
- Leave `seccomp.distribute: false`, apply no generated policies, disable
  outbound telemetry and the optional AI assistant initially. Keep observations
  local. Any later MCP endpoint requires authentication and restricted access.
- Budget for the broker and PostgreSQL, not just the node collector. Upstream
  resource measurements are not measurements of this six-node cluster.
- Review its BSL 1.1 terms before a permanent deployment. The current additional
  grant covers development/testing/evaluation and non-production use in a
  non-commercial environment; do not assume a homelab label grants every use.

Promote only reviewed policy proposals through Git after exercising startup,
restart, backups, failover and rare maintenance paths. If an AI integration is
later enabled, use the central gateway/key policy rather than a second unrestricted
assistant with separate provider credentials.
