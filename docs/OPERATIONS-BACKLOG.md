# Operations Backlog

This file is the persistent task tracker. **It is the source of truth, not the chat.**

> **Working rule (added 2026-08-03, after repeatedly losing scope):**
> Any multi-part request gets written here _before_ work starts. When a request is
> answered only partially, the untouched parts stay listed here as `[ ]` — they are
> never silently dropped because the conversation moved on. Every session should
> start by reading this file and end by updating it. Long term this moves into
> NetBox so inventory + tasks live in one queryable place.

Status key: `[ ]` not started · `[~]` in progress · `[x]` done · `[?]` needs a decision from Sean

---

## PR feedback and follow-up acceptance — 2026-11-28

- [x] Read the marked Kritika comments and inline findings at the captured PR
      heads. Eight of the nine updates landed; PG19 #5084 remains held.
      Corrected and merged Recyclarr #5187 without a permanent API service:
      direct CLI, empty server URL, unchanged midnight/Forbid schedule and
      original claim, with the measured 128/256 MiB memory budget. Corrected
      Konflate #5186 with a 128 MiB ephemeral reservation/4 GiB ceiling.
      Its removed cache sweep was not restored by that storage bound.
- [x] Publish Radar annotation tracking in `fbce49803`. Native Renovate RE2
      extraction verifies the OCI tag and annotation are two occurrences of
      one Docker dependency; native configuration validation, Flux build and
      exact-head CI passed. Other cohort upgrades merged independently.
      Radar's existing read scope was not silently expanded: root-level
      `crdGroups` is unused, and enabling its supported wildcard would need a
      deliberate permission decision. Missing private-chart credentials can
      still yield an empty CI render; the actual Radar chart was qualified
      separately, not certified by that empty result.
- [x] Verify both actual Ollama engines on 0.40.19, unchanged model digests,
      native local chat and five 384-dimensional embeddings. Minimum cosine
      was 0.9999999284914846 against 0.99999. Completed bootstrap Jobs were
      preserved; no model download or external inference was requested.
- [x] Publish and verify the independent LAN LiteLLM admin front door.
      Normal anonymous access redirects to Authentik; the machine hostname's
      UI remains 404 and liveness 200. The outside Azure check passed its HTTPS
      and public-DNS controls, then returned authoritative no-address
      `EAI_NODATA` for the private name. Four classifier tests pass; the owned
      probe was deleted and its absence verified. Inference is not gated by
      the new identity objects.
- [x] Verify the repaired Kritika runner with real completed native successors:
      52 incremental chunks at `3a29bfb0c`, then 22 at `2843e2d7b`.
      Both failed reviews had the same pre-start scheduler failure; their
      history remains retained, not erased or republished automatically.
- [x] Deploy native Kritika Authentik OIDC with a separate managed confidential
      client, strict callback, deny-default existing owner/Admin mapping and
      retained proxy identities and unchanged local recovery. A real passwordless OIDC administrator
      session and forged-state denial passed. LiteLLM's restricted local route
      passed native JSON-schema/no-thinking chat and unauthorized-model denials;
      its owner dashboard login is accepted, not an outstanding setup blocker.
- [x] Remove the redundant proxy transport after native OIDC acceptance:
      expired proxy sessions redirected API fetches across origins and stalled
      the strict-CSP dashboard. The private route now uses native session
      authentication, with old proxy objects retained for rollback; public
      webhook and authentication-surface denial checks remain required.
- [ ] Broader identity migration and stronger review-quality qualification
      remain separate. The next supervised gate uses correct-dependency,
      missing-Secret and clean-comment controls; no automatic review, approval,
      fixes, paid fallback or unsolicited public rerun was enabled.
- [x] Reverify all nine managed/generated PXE boot rules and both DNS daemons
      read-only. All three routed TFTP loaders match the serving Pod exactly.
      No gateway configuration, service, firmware or disk was changed.
- [x] Confirm Pi04's existing scoped SSH trust against the owner-operated
      console. Fresh strict SSH verifies the board, wired carrier and bounded
      network-first boot settings; all four scoped TFTP bundles match.
      Global trust, EEPROM and the occupied desktop SSD remain unchanged.
- [?] An actual RAM-only client maintenance boot still needs a scoped Pi04
  reboot/return-to-USB test. Server transfers and a ready desktop are not
  boot or lab-commissioning acceptance; no install/bootstrap is authorized.
- [x] Read-only Proxmox inventory confirms both existing hosts are standalone
      on 9.3.1, with no current guest-ID collision. Preserve guest backups/IDs
      before a future join. The separate ASRock/5700X/ECC platform is a proposed
      third host, not permission to reinstall TrueNAS, join hosts or move disks.
- [x] Current native acceptance: 188 Kustomizations, 106 HelmReleases,
      23 MCPServer/two VirtualMCPServer objects Ready; six uncordoned nodes on
      Kubernetes 1.37.3/Talos 1.14.7; three API checks and etcd status/alarms
      pass; three databases healthy; all 201 scrapes, 17 HPAs and 87 newest
      Gatus results healthy. Ceph has three monitors/six up-in OSDs/265 clean
      PGs. No unhealthy Pods or active actionable alerts remain. Watchdog and
      informational inhibition is active; two existing UPS battery
      alerts stay suppressed, not fixed.
- [x] Verify the current Radar count through the owner's legitimate Authentik
      browser session: `/api/issues` returns HTTP 200, an empty issues list
      and both total counts zero. The all-namespace UI agrees. This is Radar's
      configured check scope, not exhaustive coverage; no forged headers,
      token substitution or widened permissions were used.
- [x] Remove only the two successful, UID-guarded current-task test Pods and
      three clean qualification worktrees. Preserve original claims, failure
      history, recovery receipts, inactive proposals and the dirty older Pi
      worktree. External verification and local forwarding helpers are stopped.

The genuine Cilium/PG19 compatibility blockers in the following section remain
unchanged; neither is a missing generic upgrade approval.

## Evening PR acceptance — 2026-11-26

- [x] Review all 14 open PRs at the captured heads using the original Kritika
      comments/inline findings rather than its green completion status.
      Seven qualified PRs were merged in this pass: #5169, #5170, #5171,
      #5147, #5141, #5131 and #5125. Dashboard #5167/#5168 had independently
      auto-merged; their actual JSON, queries and imports were also verified.
- [x] Repair #631's package lookup failure at its root: the Proxmox publisher
      moved registry namespaces. Retain the exact 0.7.4 digest, verify native
      authenticated reads, and confirm the real Renovate run and dashboard
      no longer contain lookup warnings. No ignore rule or extra access grant.
- [x] Add hosted dashboard-download CI with six focused regressions and a
      required Build Success dependency. All 112 automation guards pass.
      The real new CI job passed on #5169; all three updated dashboards are
      natively synchronized. Eighteen changed PromQL expressions execute;
      the two failure-only Pods expressions correctly return no incidents.
- [x] Deploy Blackbox 12 with the previously tested unprivileged ICMP fix.
      Preserve the dedicated Zigbee job and verify its real probe.
- [x] Deploy ToolHive 0.69.1 CRDs before the operator using a temporary operator
      Helm hold. Validate 23 MCPServer and two VirtualMCPServer objects through
      the actual API server, restore the exact original hold field, and verify
      both releases and all 25 objects Ready. No new auth modes enabled.
- [x] Deploy staged LiteLLM 1.111.0 with a fresh successful database backup.
      Preserve the original claim; native health, the existing restricted
      key, one local Ollama chat and anonymous/admin/unapproved-model denials
      pass. No paid route or new component port was introduced.
- [x] Deploy kube-prometheus-stack 94.1.0 after exact-values rendering.
      Alertmanager 0.35.1 and token automount=false are live; writable
      monitoring storage and existing machine clients remain intact.
- [x] Deploy PrintGuard 3.0.1 and select Light through the native settings
      command, then verify persistence. Original settings/monitor hashes,
      three cameras, two printers, one monitor, one review, three plugins and
      the original claim are preserved. Discord stays on and actuation off.
      Native Intel CPU/ONNX benchmarking reports about 414 model inferences/s;
      that is not whole-frame throughput or detection-accuracy acceptance.
- [x] Fix Matter's failed upgrade/rollback at its measured startup CPU ceiling:
      25m caused 100% throttling before health was served. The bounded 500m
      ceiling restores native 1.6.1 health and Helm readiness without force,
      storage recreation or changing the Matter fabric.
- [x] Exclude read-only filesystems from the Ceph-named host capacity forecast.
      Native promtool controls fail with the original rule and pass with the
      fix; writable-space warnings remain active. All three backup-image
      false positives clear without deleting data or globally muting alerts.
- [x] Publish the tested NetBox/Diode producer and publisher, then merge #5158
      with the matching 4.7.6 image. Native web/worker version, plugin, inventory,
      tokens and original media claim are verified. Future base updates now
      test/publish before Renovate's grouped chart/image consumer update.
- [x] Execute the PG19 recovery prerequisites: an actual isolated logical
      restore verifies application rows, extensions, vector execution and
      indexes without another application PVC or replacing retained claims.
- [?] Keep #5084 held for actual external compatibility: the current operator
  supports PostgreSQL 15–18 and the verified VectorChord registry has no PG19
  bundle. Do not merge a primary-image-only update with PG18 extension paths.
- [x] The authorized Talos 1.14.7 group #5134 and Kubernetes 1.37.3 patch #5145
      reached all six Ready, uncordoned nodes. Kubernetes completed November 27 at
      20:08 UTC; all three API versions/readiness checks, nine static component
      images, etcd quorum and before/after native user-namespace mappings passed.
      Fresh private etcd snapshots and the original backup/restore/Ceph gates were
      preserved; #5133 auto-closed as superseded.
- [x] Make the LAN prober's anti-Prometheus hostname placement durable and
      restore monitoring without weakening ingress. All 201 scrapes and 17 HPAs
      recovered. Both rejected Cilium canaries and their diagnostic resources were
      removed; the host-only socket setting is retained for Ceph.
- [?] The underlying same-node netkit Service-return defect remains upstream
  [cilium/cilium#47913](https://github.com/cilium/cilium/issues/47913), not repaired.
  A global pod-socket-LB candidate lost Ceph monitor quorum despite passing a
  local HTTP/ingress canary; normal Git rollback restored all three monitors
  and 265 clean PGs. The route-only alternative was ineffective and reverted.
  Do not repeat either globally or migrate workload networking without
  representative storage/network qualification. Detailed evidence is in MCP.
  The new [cilium/cilium#50228](https://github.com/cilium/cilium/pull/50228)
  remains open and only introduces an ingress-done mark; all new callers
  leave it disabled. It is not yet the active fix. Related
  [cilium/cilium#50254](https://github.com/cilium/cilium/pull/50254) adds test
  permutations, not a deployed repair. A released/backported activated fix
  still needs same-node Service, ingress, Ceph and downgrade/rollback qualification.
- [x] Bound Kritika upstream stalls at 60 seconds inside its native 90-second
      provider deadline with one retry, retaining the 20-minute work allowance,
      exact free model and no-fallback/publication gates. Nineteen regressions,
      the actual chart-pinned parser and a zero-cost nonpublishing tool call passed.
- [x] Verify the actual outside monitor: the active GitHub-hosted
      [External Uptime workflow](../.github/workflows/external-uptime.yaml)
      replaced paid Azure web tests. Legacy Buddy Pushover fields are optional
      notification credentials, not Gatus/Azure login or a prerequisite for
      these free external probes.
- [x] Verify the owner's completed SAS3 disk move: six SAS members now use the
      new HBA, all six pools are ONLINE with zero inspected ZFS error counters, and
      all 36 original backup-schedule identities/fields were restored. Frigate's
      owner-resumed cameras write fresh NFS segments. The aging SMB ATA member's
      six historical UNC events remain visible; no disk/pool change or new test
      was performed by the assistant.
- [?] NAS firmware/remaining long-test qualification, protected-network/IoT work
  and stronger Kritika review-quality acceptance remain separate recorded work.

Earlier batch acceptance, before the authorized node rollout: all 186
Kustomizations and 106 HelmReleases Ready,
six nodes unchanged on Talos 1.14.6, all three CNPG clusters healthy, Ceph
HEALTH_OK with three monitors/six OSDs/265 clean PGs, all 86 Gatus endpoints
fresh and all 201 scrape targets UP. No unhealthy Pods or deleting PVs.
Only Watchdog and an informational inhibitor remain active; this is not a
claim that the Pushover credential gap or the physical UPS batteries are fixed.

## Earlier commissioning and qualification — 2026-11-26

- [x] Commission the owner's new empty NI22 HBA/backplane read-only. Both
      controllers and the new SAS3x28 enclosure were detected; eight host SAS
      links negotiated at 12Gb/s and PCIe at Gen3 x8. Original pools remained
      healthy, fresh complete cooling matched both physical fan duties, and all
      36 NAS-backed backup schedules were restored exactly. No drive moved,
      firmware flashed, driver reloaded or pool recreated by the assistant.
      StorCLI reads enclosure status OK, revision `0601` and vendor firmware
      identification `x28-66.6.1.5`; no board-approved latest/rollback pairing
      has been established.
- [x] Complete maintenance handback: the owned Alertmanager silence expired,
      Gatus loaded disabled maintenance, and the owned override/helper Jobs
      were removed. Original configuration and older UPS silences remain.
- [?] Gatus Pushover delivery is not qualified: both referenced credential
  fields have 11 characters rather than the required 30, so native validation
  ignores the provider. Correct the Key Vault values through the secret
  management workflow; no credentials were edited during maintenance.
- [~] NetBox #5155: exact 8.3.116/current-values render passed. The custom
  4.7.6 candidate passes native tests and preserves all 130 upstream packages.
  Renovate grouping and CI drift checks are implemented; sibling recipe/
  publisher publication remains owner-gated, not a deployed image update.
- [x] Address Blackbox #5147 with explicit unprivileged ICMP group permission,
      keeping restricted security. Actual deny/allow, node and Zigbee-host
      probes passed. Token/reloader findings have no active conflicting
      consumer/value here; version rollout remains a separate acceptance.
- [x] Address ToolHive #5141 ordering with CRD/operator readiness waits and
      operator HR dependency. All 31 current objects passed structural checks
      against 14 proposed CRDs. CEL/authentication/controller rollout remain
      native acceptance checks, not claims from schema success alone.
- [x] Qualify LiteLLM #5131 in an isolated old-to-new database stage: exact
      entrypoint/arguments, health/readiness, managed-key policy, local protocol
      routing and denials passed. No production credentials, real/paid model
      calls or new service ports were used. Production rollout remains separate.
- [?] Choose PrintGuard #5125 model deliberately. Existing monitor is enabled
  with Discord notifications but no pause/cancel action. Same-node, one-CPU
  synthetic full-HD checks measured conservative frame capacities around
  40.3 FPS Legacy, 36.6 Light and 18.9 Standard versus the active 15 FPS camera.
  Keep actuation off; do not invent an environment variable. These are capacity
  checks, not detection accuracy or live camera acceptance.
- [?] Keep PG19 #5084 held: current CNPG 1.30.2 support policy lists PG15–18;
  no PG19 VectorChord bundle was published in the verified registry lookup.
  The PR also retains the PG18 bundle/library paths. Backup/capacity/restore
  preparation can advance; changing production image alone cannot.
- [x] Resolve the self-authored Talos #5148 approval problem without unsafe
      stack merging. Exact consistency CI passed; reviewed commits were
      fast-forwarded only into the unprotected Renovate branch. GitHub now
      reports #5148 merged into that branch, not main. Bot-authored #5134
      includes the fix and remains the separately approved node rollout.
      Main/Tuppr were not advanced.
- [?] One purchased 8TB SAS drive has a retained completed long test; the
  other's retained records contain short tests only. Neither retained log
  showed a failure. No new test was started; complete the missing long-test
  qualification before describing both as fully tested.

---

## Current priority pass — 2026-11-25

This status supersedes the historical August inventory and empty-NAS claims
below. New operational findings belong in MCP; this list tracks requested work,
not private account, billing, device-identity or application data.

- [x] Deliver three validated, complete VS Code settings/workspace replacements
      with exact paste destinations; preserve permissions and chosen features.
      No live editor settings were changed.
- [x] Diagnose the current OTBR crash loop from the native RCP mode, restore
      Ethernet rather than USB, preserve its firmware/dataset/PVC, and verify
      actual Thread leader state from Home Assistant.
- [x] Verify Actions Runner's earlier ephemeral-PVC scheduling warnings cleared
      into a successful real runner job; do not restart healthy controllers.
- [x] Retire only the parked Eufy bridge's inactive Service. The active native
      Home Assistant integration needs no bridge; keep the rollback PVC,
      credential wiring and backups.
- [x] Restore Kritika model availability and native full work allowances.
      The explicit zero-priced Nemotron 3 Ultra route passed live catalogue,
      deployed-configuration and real native tool-call checks. Historical
      Cohere failures, including PR #5067, retain their original failed status.
- [?] Qualify stronger Kritika review quality, not just availability.
  Both native four-control runs scored 3/4; the 0.0.123 controls still report
  unchanged digest advice and overgrades/duplicates real faults despite
  deployed evidence/severity rules. Keep those receipts and the aborted
  pre-inference attempt. Paid-model qualification needs an approved enforced
  cap; automatic reviews/approval/fixes remain disabled. Upgrading the runtime
  to 0.0.124 or 0.0.126 is not a new quality-qualification pass.
- [x] Review and deploy Kritika #5100 to 0.0.124. Exact-head CI/render and
      native health/readiness passed; application/tools images remain paired,
      four PVC identities unchanged, PostgreSQL stays on 18.7 and the optional
      Linear integration remains unconfigured.
- [x] Repair Kritika repository enrollment at both the SQL and signed-webhook
      boundaries. Additional public repositories under the approved owner now
      allow explicit native dashboard opt-in. Eighteen focused gateway tests
      and native rollback/live SQL controls passed; private/foreign repositories
      remain blocked and no additional repository was enabled automatically.
- [x] Deploy Kritika #5120 to 0.0.126 after exact source/render review, an idle
      work check, a consistent database-backup receipt and rollback-only
      rehearsal of both one-way migrations. Native health/readiness, paired
      images, fresh isolation and enrollment checks passed; four claims and
      PostgreSQL 18.7 were preserved. All temporary holds were restored.
- [~] NAS01 staging qualification: the owner removed the rejected disk and
  rebuilt a nine-member RAIDZ1. Fresh native reads show all data pools healthy
  with zero actual data/special/log member counters. This is not a new burn-in,
  a matched long-test history or permission to resume bulk migration.
  See [the current follow-up](NAS01-POST-MIGRATION-DESIGN.md#read-only-follow-up--2026-11-25).
- [x] Add the missing disk-change/cooling-dependency procedure. SMFC and
      smartctl-exporter inventories must match actual hardware; the watchdog
      derives counts from the same SMFC configuration and cannot autodiscover
      omitted additions. Preserve emergency duty and require fresh complete
      readings plus physical BMC duty verification. No live fan config changed.
- [x] Close the monitoring gap with a raw pending-sector alert independent
      of overall SMART. Native promtool regressions failed before and passed
      after the change; the exact Flux build and deployed rule were verified.
      The alert adds no disk polls and is not a hardware repair.
- [?] Review RAIDZ2 staging capacity and member replacement before any rebuild.
  A hot spare is not another parity disk. Reusing NAS02 donor disks removes
  that source rollback; independent restorable copies remain mandatory.
  Passive SES revision and the SAS2-specific utility reference were collected
  for the existing enclosure support ticket; no firmware was flashed.
- [~] NAS migration readiness: fresh logical-byte inventory, actual pool/vdev
  mapping, bounded isolated target verification and a consistent Auditorr
  SQLite backup. See [the current readiness section](NAS01-POST-MIGRATION-DESIGN.md#current-readiness--2026-11-20).
- [~] Prepare the NAS01/NAS02 as-built bakeoff on the current LSI 9207-8i/front
  backplane. Matched workload/caching/safety protocol and read-only preflight
  are recorded in [the bakeoff section](NAS01-POST-MIGRATION-DESIGN.md#nas01-versus-nas02-bakeoff).
  Twelve real NAS01 `staging` trials and fio-plot graphs/raw results/runnable
  tooling are delivered; these are 30-second exploratory reads, not a
  cold-cache or matched NAS02 win. NAS02/network/SMB/NFS lanes remain pending
  storage qualification and isolated scratch-write approval on NAS02.
- [~] PrintStash: the delivered link-session candidate is installed, but the
  owner's current failure is now the subsequent private-file download.
  Preserve Connected pairing; investigate that stage separately rather
  than repeating link-query, file-count or login diagnoses. Actual
  owner-browser capture remains an acceptance gate.
- [x] Deliver the 0.14.2 test extension/source and prepare a permanent unpacked
      Apps folder. Edge runs from that folder: retain it, load the new path and
      pair once if the extension ID changes. Signed-in native file downloads
      returned 200; page-fetch CORS failures and synthetic tests do not prove an
      installed-extension capture succeeds.
- [x] Verify Maddy #5063 on 0.9.8: two ready replicas, native EHLO/NOOP 250
      and strict TLS/forced outgoing AUTH LOGIN 235. The earlier SMTP-target
      LOGIN fix remains supported. No test email or end-to-end receipt was sent.
- [~] Finish the selected complex-upgrade action plans. The current #5084
  targets the standard `kritika-db` PostgreSQL image and policy installer,
  not the main database. It still leaves the mounted `pg18` VectorChord bundle
  and PostgreSQL 18 library/control paths unchanged, although the live database
  uses both VectorChord and pgvector. Keep it held for a verified compatible
  extension bundle, operator support and a rehearsed 18-to-19 data migration,
  backup/restore and rollback plan; an approved image-only PR is not that plan.
  Dispatcharr #5033 is deployed on 0.34.1; offline
  profile/guide setup and real export consistency are complete, but live-feed
  playback/GPU/client acceptance and deliberate Plex tuner selection remain.
  Preserve the existing Plex DVR/mappings rather than recreate them. New
  plugin-history variables added by the cloud agent are valid upstream
  defaults, not a required defect fix; preserve that user-requested commit.
  Keep node/cluster maintenance separate from ordinary app updates.
- [x] Deploy and verify the bounded MCP/app patch cohort: NAS MCP #5113,
      Grafana MCP #5135, MKTXP #5130 and brrpolice #5144. Native MCP reads,
      Grafana datasource/Prometheus reads, exact renders, actual running images
      and applicable original PVC identities were checked.
- [x] Deploy Ollama #5129 to 0.40.18 only after the native review queue drained.
      Workstation registry DNS blocked flate, so a checksum-verified deployed
      chart artifact supplied an exact offline old/new render; only the image
      changed. Both services passed real local chat/embedding checks: five
      finite 384-dimensional cases had minimum cosine 0.999999928 against the
      required 0.99999. Model digests, original claims and completed
      `IfNotPresent` bootstrap Jobs were preserved; no model pull reran and
      cloud stayed disabled. This is not a new reviewer-quality qualification.
- [~] MKTXP's HTTP target is UP but the existing external-switch collection is
  not healthy: only exporter self metrics are available. The configured
  hostname resolves to the documented management address, but API-SSL TCP 8729
  is unreachable from its Pod. No credential was sent to an unverified
  replacement target and no DNS/switch/firewall change was made. Repair needs
  an approved protected-network scope; do not call HTTP readiness router health.
- [x] Investigate the OSD-down notifications after the independently merged
      Rook #5138 update. Operator/Pod/Prometheus timelines match a completed
      sequential OSD rollout, not a Talos upgrade. Native Ceph, workloads and
      all database clusters recovered healthy; node-upgrade PRs remain held.
- [x] Produce the formal local-first IoT gateway comparison and phased
      consolidation strategy, delivered privately to Windows Downloads.
      Native Hue/OTBR reads and HA model/protocol inventory were checked;
      no pairing, reset, physical-device operation or hub retirement occurred.
- [x] Respect the owner's working Home Assistant `truenas_ce` migration.
      The existing credential also passed supported native API/MCP reads.
      Do not reinstall the obsolete provider or claim the owner-fixed repair
      as an assistant deployment. Existing ZFS/SMART browser views work; only
      core/targeted coverage was checked, not every optional dashboard panel.
- [~] Continue bounded SSO rollout. Autobrr now has an app-owned, owner-subject
  restricted native OIDC option with strict callback/PKCE and bad-state
  rejection. Original PVC/password login and API behavior are preserved;
  automatic redirect stays off. Real owner login/logout awaits the normal
  Authentik browser session. HA integration/role/session compatibility and
  protected-device RADIUS/SSID changes retain their separate acceptance gates.
- [~] Spatial Context is already installed/loaded. Deliver the local
  Sweet Home 3D/manual-measurement and mobile-capture workflows; actual
  measured floor geometry remains an input, not something to invent.
- [x] Persist five additive overlapping profiles from cached channel/guide
      metadata and fill five exact regular-guide mappings using existing current
      programme rows. Native serializer rollback and real HDHR/M3U/XMLTV
      consistency passed for every profile. Other channel fields, memberships
      and Plex configuration were preserved; no refresh task, provider download
      or stream was started. Live event/source availability remains unverified.
- [?] Approve concise AI-disclosed DNS RecordError/mobile-review-context PR
  drafts. Both candidate branches are pushed/validated; no new PR has
  been opened. The mobile button invokes native Copilot code review, not
  a custom coding-agent profile or Kritika.
- [~] Preserve hardware/maintenance alerts rather than silence them. The removed
  disk's incident remains historical; the Rook OSD alerts resolved after its
  rollout. No active operational/Ceph incident remains; distinguish Watchdog
  and informational routing inhibitors from device failures. Two existing
  UPS battery-replacement alerts remain silenced, not repaired. Do not cancel protected
  source maintenance or run a bakeoff through it. Recheck full active/suppressed
  states and deleting PVs at the next acceptance pass.
  Earlier GitHub notification primary/secondary limits recovered through the
  normal credential/cooldown path, not credential rotation or a bypass.
- [x] Assess Scrutiny as an optional focused SMART UI. It has separate
      host collectors/web/InfluxDB and does not automatically reuse
      smartctl-exporter data. No deployment or duplicate polling was started;
      resolve the SAS fault and collection design first.
- [x] Review Klipper 0.14 against both live printers without updating them.
      Fdm02 runs the release commit's parent; fdm01 is three commits behind,
      with only an unused i2c-header removal between its source and the tag.
      The release marker alone does not require reflashing all MCUs. Preserve
      exact board build profiles and Eddy calibration before a later upgrade;
      legacy `TEST_SPEED` and timelapse macro compatibility need attention.
- [ ] Resolve the repeated SAS temperature-command stalls and complete
      meaningful disk/path stability acceptance before bulk migration. The
      SMFC fallback is only a partial mitigation; preserve emergency cooling.
- [ ] Normalize the private SMB home/account layout and preserve SSH state
      before any approved SMB target rebuild. Final `data` naming must include
      live export/mount consumers.
- [ ] Finalize staging parity, hardlink-closed copy assignments, UID/ACL and ABB
      recovery, independent backup/restore and final scrub/hash/client gates.
      NAS01 `backups`, `local`, boot and all NAS02 source data remain protected.
- [ ] Stage protected Proxmox/gateway maintenance with rollback. Cached updates
      remain; investigate pve01's explicit kernel pin before changing it.
      Do not combine maintenance, ISP cutover, ONU relocation and HA activation.

---

## A. Active program — nas01 storage design (requested 2026-08-03)

**Context Sean gave:** nas01 is greenfield, no data needed preserving. The ask was
never "just build a pool" — it was **design options → benchmarks → optimization →
baseline**, chosen against his actual workloads and the hardware present. That did
not happen; `vault` was created unilaterally with one `kopiur` dataset and no
rationale. This section is the redo.

- [ ] P0: Write up **why the current `vault` layout exists** (6× 2-way mirror + mirrored
      Optane SLOG + 1 L2ARC) and its trade-offs — Sean never got an explanation
- [ ] P0: Produce **≥3 design options** with explicit trade-offs (capacity vs IOPS vs
      resilience vs rebuild risk), costed against hardware actually on hand
- [ ] P0: Benchmark plan + **baseline numbers** (only `seqwrite1m = 788.3 MB/s` exists so far)
- [ ] P0: Post-design optimization pass (recordsize per dataset, ashift, compression,
      special vdev, ARC/L2ARC decision) — all measured, not folklore
- [ ] P1: Charts/graphs of results, not just tables (Sean asked for this explicitly)

### A.1 What currently depends on nas01 (must not break)

- [x] P0: **ANSWERED 2026-08-03 — nas01 holds ZERO data and can be rebuilt freely.**
      Evidence: - Exactly **one** reference to nas01 in all of `kubernetes/`: netboot-xyz mounts
      `nas01.in.homeops.ca:/mnt/vault/netboot` for ISO assets. - That directory is **empty** (no ISOs were ever placed there). - kopiur's only `ClusterRepository` is **`nas02`** — backups do **not** go to nas01.
      The `vault/kopiur` dataset exists but is unused (96 K). - `vault` total allocated: **1.96 MB** across `vault/kopiur` + `vault/netboot`.
      **Implication: no cutover, no fallback, no data preservation required.** The pool
      can be destroyed and rebuilt to whatever design we choose. The only cleanup is
      recreating a `netboot` dataset afterwards (or repointing netboot-xyz).

### A.2 Drive inventory available to the design

| Qty | Device                           | Where                        | Notes                                   |
| --- | -------------------------------- | ---------------------------- | --------------------------------------- |
| 12  | mixed HDD (6×4TB, 4×8TB, 2×10TB) | in nas01 `vault`             | current pool                            |
| 4   | 12TB Ironwolf                    | **in nas02**                 | free after migration completes          |
| 1   | 12TB Ironwolf                    | **on desk, new spare**       | → 5× 12TB total                         |
| 4   | 20TB Ironwolf                    | ? confirm location           |                                         |
| 4   | Crucial P3 1TB NVMe              | nas01 carrier, `CPU2 SLOT 5` | **3 stranded — bifurcation off**        |
| 2   | Intel Optane P1600X 118G         | nas01 M.2-C1/C2              | SLOG mirror                             |
| 2   | SATADOM 60G                      | nas01                        | boot-pool (currently **no redundancy**) |
| 3   | 2.5" SATA SSD                    | spare                        | Sean suggests → pve01 instead           |

- [ ] P0: **Fix PCIe bifurcation** (`CPU2 SLOT 5` → `x4x4x4x4`) to recover 3 NVMe.
      Needs reboot window. No BMC creds stored — iKVM at `192.168.99.45` or `sum`.
- [ ] P1: Confirm location/count of the 4× 20TB Ironwolf
- [ ] P1: Chassis: 36 front bays (12 used) + 24 rear bays — rear needs **3D-printed trays**
- [ ] P2: `boot-pool` redundancy — `sdn` is healthy+idle, can mirror (destroys old `rpool`)

### A.3 Networking for nas01

- [ ] P1: Decide NIC. Options:
      (a) **Silicom PE310G4i71LB-XR** quad SFP+ — on hand, but full-height bracket,
      needs a 3D-printed half-height bracket designed
      (b) **ConnectX-3/4 dual SFP+** from eBay — cheap, but need guidance on which
      models cross-flash and which genuinely support **RDMA**
- [ ] P1: Produce a "what to look for on eBay" note for CX3/CX4 (model numbers,
      OEM-branded vs retail, firmware cross-flashing, RoCE support caveats)

---

## A0-mcp. MCP coverage gaps (raised 2026-08-05)

- [ ] P2: MCP servers wanted for: **Omada**, **Proxmox**, **MikroTik** (`ext01`,
      management-only so lower value), **XGS-PON** (`xgspon01.in.homeops.ca` — the
      Bell Fibre demarc, relevant to the 8 Gbps dispute)
- [ ] P1: The 4 existing ToolHive MCP servers (kubectl, flux, brocade, opnsense) are
      **Ready and Running but only on ClusterIP** — no HTTPRoutes, and no entries in
      `.vscode/mcp.json`. They are unreachable from the editor. Expose them like radar
      (`https://radar.homeops.ca/mcp`) and register them.

---

## A0. NETWORK — VLAN1 cannot be tagged (raised 2026-08-05, HIGH PRIORITY)

### Root cause (Sean's diagnosis — correct)

On Brocade ICX (FastIron), **VLAN 1 is the DEFAULT-VLAN and cannot be tagged** while it
holds that role. Ports are untagged members of it; trunks carry it as native/untagged
only. Same historically true on Omada.

**The fix Sean used before and removed:** set the default VLAN to an unused dummy id
(e.g. **4090**), which frees VLAN 1 to behave as an ordinary taggable VLAN. OPNsense
never needs to know 4090 exists. Sean dropped this when upgrading to ICX6610-48P and
also removed it from Omada (`oc01`) — the problem likely returned then.

- [ ] P0: Verify `default-vlan-id` on **core01** (and any second ICX) and whether it is
      still 1
- [ ] P0: Plan the change to `default-vlan-id 4090` — **disruptive**: it re-homes every
      untagged port, needs a maintenance window and console/OOB access as fallback
- [ ] P0: Re-apply the same dummy-default-VLAN trick on **Omada (`oc01`)**
- [ ] P1: Verify pve01 then receives VLAN1 **tagged** cleanly to/from OPNsense
- [ ] P1: Re-test Omada device adoption afterwards (likely the same root cause)

> ❌ **Rejected as bandaids (2026-08-05):** adding `opt2` to the `High_Trust` interface
> group, or adding a targeted LAN pass rule. Both mask a layer-2 tagging fault with a
> layer-3 permit and would leave the real defect in place.

### Keep VLAN1 — decided

VLAN1 stays. It is the vendor dumping ground for factory-default devices and is worth
having **precisely so it can be monitored and restricted**. The goal is: everything real
runs on explicit tagged VLANs; VLAN1 exists, is contained, and is watched.

### Verified facts (2026-08-05)

- `core01` VLANs configured: **1 10 42 50 70 99** (VLAN 90 is NOT on the switch)
- VLAN 10 has **no untagged ports**; only tagged on the trunk/DualMode uplinks
- gw01 interface map: `opt2`=vlan0.1 LAN · `opt3`=vlan0.10 Trusted · `opt4`=vlan0.42
  Servers · `opt5`=vlan0.50 Guests · `opt6`=vlan0.70 IoT · `opt7`=vlan0.99 Mgmt
- Interface groups: `High_Trust`=opt3,opt4,opt7,opt8 · `Low_Trust`=opt2,opt5,opt6 ·
  `Untrust`=opt1,opt9
- `mgmt_hosts` alias contains **both** 192.168.0.115 and 192.168.10.115 — the
  workstation has a presence on VLAN1 _and_ VLAN10
- pve01 OVS: `bond0` has `tag=1 vlan_mode=native-untagged`; `tap100i0` (gw01 net0) is an
  untagged **trunk** port
- ✅ `iperf3 testing` rule (seq=1000, opt6/opt2/opt4 wide open) — **disabled by Sean**

### A0-c. access02 unreachable / un-adoptable — ROOT CAUSED + FIXED 2026-08-05

**Symptom:** Omada showed access02 at `192.168.0.176`; that address was dead; the switch
could not be adopted and its web UI appeared unreachable. Suspicion fell on VLAN tagging
on access02. **access02 was not at fault.**

**Root cause — one DHCP lease slot, two claimants.** access02 ran DHCP on _both_
`interface vlan 1` and `interface vlan 99`, from the **same chassis MAC and the same
client-id** (`01:5c:a6:e6:b6:b4:44`). dnsmasq keys leases by client-id, so it can hold
only **one lease per switch**. The two interfaces fought over that slot, the VLAN1 client
won, and the address silently drifted `.176 → .177` while the controller kept the stale
value and kept trying to manage a dead IP.

Evidence that isolated it (all from gw01, which is L2-adjacent on `vlan0.99`):

| Probe                                                      | Result                                           |
| ---------------------------------------------------------- | ------------------------------------------------ |
| `http 192.168.99.22` from src .99.1/.99.2/.42.1/.10.1/.0.1 | **200 from every subnet** → no management ACL    |
| `http 192.168.0.176` from src .0.1 and .99.1               | **000 / no response** → address is dead          |
| `arp` for chassis MAC                                      | `.0.177` on vlan0.1 **and** `.99.22` on vlan0.99 |
| dnsmasq leases                                             | single entry `5c:a6:e6:b6:b4:44 → 192.168.0.177` |

**Fix applied (Sean, via web UI):** VLAN1 interface → _IP Address Mode: None_. Switch is
now single-homed:

```
access02# sh ip route
C  192.168.99.0/24 is directly connected, VLAN99
```

Releasing the VLAN1 address deleted the _only_ lease record for that client-id — taking
VLAN99's record with it — which confirms the shared-slot diagnosis. Reservations already
pin both switches, so `.22` survives renewal:

```
dhcp-host=5c:a6:e6:b6:b4:66,192.168.99.21,access01
dhcp-host=5c:a6:e6:b6:b4:44,192.168.99.22,access02
```

> **Do not delete VLAN 1 on JetStream switches** — it is the system default VLAN and
> `no vlan 1` is rejected. Setting the _interface_ to IP Address Mode: None is the
> supported way to remove the address. Never touch the VLAN99 interface's admin status;
> that is a console-recovery event.

**Emergency access pattern (reusable).** When a device's web UI is unreachable from the
workstation but gw01 can see it, tunnel rather than factory-reset:

```sh
ssh -f -N -L 18022:<device-ip>:80 -L 18443:<device-ip>:443 sean-admin@gw01.in.homeops.ca
# then browse http://localhost:18022  (VS Code auto-forwards the remote port)
```

### A0-d. Why cross-VLAN Omada adoption has never worked

**DHCP option 138 is emitted on exactly one VLAN, and is double-gated.**

```
dhcp-option=tag:b16ad63f…,tag:vlan0.1,138,192.168.99.240   ← only vlan0.1
dhcp-range=tag:vlan0.1,set:b16ad63f…,192.168.0.100,192.168.0.199,86400
dhcp-range=tag:vlan0.99,192.168.99.100,192.168.99.199,86400 ← no set: tag, no option 138
```

The `b16ad63f` tag is set only for clients that take an address **from the VLAN1 pool**.
Devices with `dhcp-host` reservations (access01/access02) get their address outside the
pool, so they likely never receive option 138 _even on VLAN1_. This is why firewall
rules, `udpbroadcastrelay` and DHCP options all appeared to do nothing — the option was
never reaching the devices.

**Two controllers are live simultaneously** — a strong candidate for historical adoption
thrash:

| Controller                               | Address        | omadacId                           | Ver      | Ports verified 2026-08-05               |
| ---------------------------------------- | -------------- | ---------------------------------- | -------- | --------------------------------------- |
| Synology (`oc01`, nas02-bond0) — **old** | 192.168.99.240 | `5ab5f216de322fbb7001176694c5c6ed` | 6.3.0.36 | 8043, 29814 OPEN                        |
| Kubernetes (multus) — **new**            | 192.168.99.30  | `4963024d89365c3635a5069d5fcc84fe` | 6.3.0.32 | 8043, 8088, 29811-29814 OPEN, https 200 |

The k8s controller pod carries **three** interfaces — `eth0` cilium, `net1` 192.168.0.30
(VLAN1), `net2` 192.168.99.30 (VLAN99) — and binds discovery on `udp6 :::29810`.
So it can talk to factory-default gear on VLAN1 _and_ provisioned gear on VLAN99.

> ⚠️ **Correction (2026-08-05): the multus interfaces are NOT missing routes.**
> `cat /proc/net/route` inside the pod shows only `eth0` entries, which looks like the
> VLAN legs have no connected route. They do. Both NADs chain the **`sbr`
> (source-based routing)** plugin after `macvlan`, which by design moves each
> interface's routes into its own policy-routing table with matching `ip rule`
> entries — `/proc/net/route` only ever shows the _main_ table. Verified working:
> `wget` from the pod reaches both 192.168.99.21 and 192.168.99.22.
> **Do not "fix" this** by adding connected routes; it is correct as-is.

**Correct inform URL for the new controller:**

```
omada://192.168.99.30?dPort=29810&mPort=29814&omadacId=4963024d89365c3635a5069d5fcc84fe
```

> ⚠️ `6a019344fa47ff44e14dc383` was tried first and is **wrong** — 24 hex chars is a
> MongoDB ObjectId, not an omadacId (32 hex). A device informing an unknown omadacId
> never appears in the controller at all. Always read the real value from
> `curl -sk https://<controller>:8043/api/info`.

> ⚠️ **Migration blocker:** the new controller (6.3.0.32) is _older_ than the Synology
> one (6.3.0.36). Omada refuses to restore a backup into an older controller. Bump the
> k8s image to ≥ 6.3.0.36 before attempting a site migration, or rebuild config by hand.

### A0-f. ⭐ Why VLAN99-only adoption has NEVER worked — PROVEN 2026-08-15

**Answer to "is VLAN1 required for provisioning?" — NO. TP-Link is not the problem.
The dnsmasq config makes option 138 impossible to deliver on VLAN99.**

Sean copied the working LAN option onto the Management interface. It is present:

```
line  66: dhcp-range =tag:vlan0.1,  set:b16ad63f...,192.168.0.100,192.168.0.199,86400
line  77: dhcp-range =tag:vlan0.99,                 192.168.99.100,192.168.99.199,86400
line 142: dhcp-option=tag:b16ad63f...,tag:vlan0.1, 138,192.168.99.30
line 163: dhcp-option=tag:b16ad63f...,tag:vlan0.99,138,192.168.99.30   <-- copied
```

**dnsmasq ANDs multiple `tag:` conditions on a `dhcp-option` line.** Line 163 therefore
fires only for a client that has BOTH `b16ad63f…` AND `vlan0.99`.

`set:b16ad63f…` occurs **exactly once in the whole config — on the VLAN1 range (line 66)**.
Verified: `grep -c 'set:b16ad63f' = 1`.

So a client on VLAN99 can never hold that tag, and **option 138 has never once been
emitted on VLAN99**. Every "VLAN99-only" device came up, got an address, and was never
told where the controller was. Turning VLAN1 back on "fixed" it purely because that is
the only scope where the tag gets set.

**Fix (gw01, one field):** Services → Dnsmasq DNS & DHCP → DHCP options → the row for
interface _Management_ → **clear the Tag field** (it currently carries the LAN tag).
Leave interface = Management, option = 138, value = `192.168.99.30`.
Equivalent CLI shape: `dhcp-option=tag:vlan0.99,138,192.168.99.30`.

Verify after applying:

```
grep 'dhcp-option=.*,138,' /usr/local/etc/dnsmasq.conf
# the vlan0.99 line must NOT contain b16ad63f...
```

Then factory-reset the EAP650-Wall on 1/1/48 (already `Pvid 99`, saved to startup-config).

> Also still true from A0-e: a device with a **static** management IP never DHCPs, so it
> can never receive option 138 regardless. access01/access02 are static — they must be
> factory-reset (or given the inform URL manually) to adopt.

### A0-e. NET-NEW adoption on VLAN99 only — COMPLETE ROOT CAUSE (2026-08-09)

Sean is **cutting over, not migrating** (clean DB — the beta-test junk stays behind).
So the gate is _"can a factory-default device be adopted with VLAN1 gone?"_, not
_"can existing devices be moved?"_. Verified state on 2026-08-09:

- New controller is now **6.3.0.42** (image bumped), `device` collection = **0**,
  no management VLAN configured, no discovery/pending records ever written.
- Both access switches respond on VLAN99 but **tcp/29812 (adopt) is CLOSED** — they
  are held by the old controller, not in an adoptable state.

**A factory-default Omada device tags nothing. All its traffic is untagged.** So it
lands on whatever the switch port's PVID is. Two independent faults both force that
onto VLAN1:

**Fault 1 — every AP/switch port has PVID 1.** `show interfaces brief`:

```
1/3/3  access01-1/0/9  Tag Yes  Pvid 1     <- tagged 10,42,70,99 / UNTAGGED vlan1
1/3/4  access02-1/0/9  Tag Yes  Pvid 1
1/3/5  ap01            Tag Yes  Pvid 1
```

VLAN1 is `by port` with no explicit member list, so on FastIron every port not
untagged elsewhere is implicitly untagged in VLAN1. Ports that _are_ moved read
`Pvid 99` (kvm01, hdmi01, pdu02, ups02, pve02, ext01 on 1/1/8…1/1/26) — proving the
pattern already works on this switch.

**Fault 2 — option 138 is still only on the VLAN1 scope**, and now points at the new
controller, so it is right value / wrong VLAN:

```
dhcp-option=tag:b16ad63f…,tag:vlan0.1,138,192.168.99.30   <- vlan0.1 ONLY
dhcp-range=tag:vlan0.99,192.168.99.100,192.168.99.199,86400  <- no option 138
```

A device landing on VLAN99 therefore gets an address but is never told where the
controller is.

**Fault 3 (access02 only) — the uplink is a dynamic LACP LAG.** A factory-default
TL-SG3210XHP-M2 does not speak LACP, so resetting it collapses the bundle:

```
lag access02 dynamic id 4
 ports ethernet 1/3/4 ethernet 2/3/4
```

Reset access02 as-is and it comes back with no working uplink. The LAG must be
undeployed to a single port _before_ the reset.

**Fix — no VLAN 4090 native-VLAN migration is required.**

1. **gw01** — add option 138 to the Management scope
   _Services → Dnsmasq DNS & DHCP → DHCP options → `+`_
   Interface `Management (opt7)` · Option `138` · Value `192.168.99.30`
   (Rollback: delete the row. Additive only; existing devices are unaffected because
   they hold static/reserved addresses and are already adopted.)
2. **core01** — give the device an untagged-99 port.
3. Factory-reset the device. It boots untagged → VLAN99 → pool `.100-.199` →
   option 138 → informs `192.168.99.30` → appears in the new controller.
4. **Leave "Management VLAN" unset in the new controller.** Devices then stay
   untagged on VLAN99 permanently, which is what makes VLAN1 deletable and what
   makes every _future_ device (new switch, new EAP, RMA swap) adopt with zero
   manual steps.

**Zero-risk proof first — spare EAP650-Wall, no live device touched.**
`1/1/44`–`1/1/48` are free, unnamed, link-down, PoE-capable. Use `1/1/48`:

```
conf t
vlan 99
 untagged ethernet 1/1/48
exit
interface ethernet 1/1/48
 port-name eap-adopt-test
 inline power
exit
write memory
```

Rollback: `vlan 1 / untagged ethernet 1/1/48`.
Plug the EAP650-Wall into 1/1/48 (factory-reset it first — hold Reset ~10 s).
Pass = it appears under _Devices → Pending_ in the k8s controller within ~2 min.

**Then access02**, in this order (step 1 drops access02 and everything behind it):

```
conf t
no lag access02          # or: lag access02 dynamic id 4 / no ports ethernet 2/3/4
vlan 99
 untagged ethernet 1/3/4
exit
write memory
```

then factory-reset access02, adopt it, re-create the LAG from the Omada side first
and the Brocade side second.

Why the earlier adopt attempt failed (controller log, 2026-08-05 05:30):

```
errorCode=-39002  "Device adoption failed because the device does not respond to adopt commands."
AdoptOneDeviceStatusResultVO(mac=5C-A6-E6-B6-B4-44, status=22)
```

The controller was sending adopt commands to the stale `192.168.0.176`. Fixed by A0-c.

- [ ] P1: Add **option 138 → 192.168.99.30** on the VLAN99 scope, **ungated by any tag**
- [ ] P1: Re-point the existing VLAN1 option 138 from `.240` → `.30`
- [ ] P1: Stop the Omada package on nas02 once `.30` has adopted everything
- [ ] P1: Upgrade k8s omada-controller to ≥ 6.3.0.36 if the site config is to be migrated
      rather than rebuilt
- [ ] P2: Set the inform URL on remaining devices (APs — method unproven; switches OK)
- [ ] P2: Decide the standing provisioning procedure for factory-default gear
      (land on VLAN1 → set VLAN99 IP + inform URL → move off VLAN1)

### Environment facts corrected 2026-08-05

- **dnsmasq is the DHCP server** on gw01 — _not_ Kea (`kea enabled=0`) and _not_ ISC
  (`no <dhcpd> section`). Config: `/usr/local/etc/dnsmasq.conf`;
  leases: `/var/db/dnsmasq.leases`. `pgrep` misses it; confirm with
  `sockstat -4 -l | grep -w 67` (runs as `nobody`).
- dnsmasq listens on `vlan0.1,vlan0.10,vlan0.42,vlan0.50,vlan0.70,vlan0.99,wg0` and has
  a `dhcp-range` on **every** VLAN — so "no DHCP on VLAN42" is _not_ a thing.

#### Default-gateway design (deliberate — do not "fix")

| VLAN       | DHCP router (opt 3) | Via        |
| ---------- | ------------------- | ---------- |
| 10 Trusted | 192.168.10.4        | **core01** |
| 42 Servers | 192.168.42.4        | **core01** |
| 99 Mgmt    | 192.168.99.4        | **core01** |
| 1 LAN      | 192.168.0.1         | gw01       |
| 70 IoT     | 192.168.70.1        | gw01       |

Trusted VLANs route via core01 so inter-VLAN traffic bypasses the firewall; core01's own
default is `ip route 0.0.0.0/0 192.168.42.1` (gw01), and core01 runs BGP with the k8s
nodes so it holds the `192.168.69.0/24` LoadBalancer routes. gw01 reaches VLAN69 only
_through_ core01 (`192.168.69.0/24 via 192.168.42.4`) — so pointing a management device
at gw01 instead of core01 causes a hairpin for anything in the LB range.

> A device that changes interfaces keeps its old lease until it re-leases, and will be
> missing option 3 until then. Prefer adding `ip route 0.0.0.0/0 192.168.99.4` over
> toggling the VLAN99 interface — losing VLAN99 on a single-homed switch is a serial
> console recovery.

> `192.168.69.x` LoadBalancer VIPs do **not** answer ICMP (not even from gw01). Test
> them on their service port, never with ping.

- ⚠️ **Unknown / not yet verified:** the OPNsense firewall rules could not be read —
  parsing `filter/rule` out of `/conf/config.xml` returned empty, so the rule set is
  _not_ where expected. The `High_Trust`/`Low_Trust` analysis in A0 above is therefore
  still **unconfirmed**. Do not act on it until the rules are actually read.

### ⚠️ Correction: VLAN 90 is NOT dead config

Previously flagged for removal from `talos/nodes/*.yaml.j2`. **Wrong.** VLAN 90 is
intended for **WireGuard remote-access**; it is simply not implemented yet. **Do not
remove it.**

- [ ] P2: Implement VLAN 90 / WireGuard remote access properly

---

## A0b. Infrastructure-as-Code via device APIs (raised 2026-08-05) — THE BIG ONE

> Sean: _"if this truly was implemented correctly, my entire infrastructure could become
> exactly what the purpose of this repository is for. A single source of truth and
> preventing a lot of the fuck ups between me needing to manually configure things."_

The cluster already self-provisions Service IPs, HTTPRoutes, DNS and certs. Extend that
model **outward to the physical estate** so infrastructure is declared in git, not typed
into web UIs.

- [ ] P1: **OPNsense API** integration — provision/deprovision firewall rules, internal
      IPs, DNS entries, ACME public certs from cluster state
- [ ] P2: Extend to the **Omada API** (network/device config)
- [ ] P2: Extend to the **TrueNAS API** (datasets, shares, snapshot tasks)
- [ ] P2: Design note — needs an operator/controller pattern with reconciliation and
      drift detection, not one-shot scripts, or it rots like any manual config
- ⚠️ Blocker found: the current OPNsense API key returns **403 on `firewall/filter`** —
  it is scoped for diagnostics/read only. Any automation needs a properly scoped key.
- ⚠️ Same class of blocker confirmed 2026-08-09: the key also 403s on the **Kea** and
  **dnsmasq** modules, so DHCP options (like Omada's option 138) cannot be automated
  either. One properly-scoped key unblocks both.

### A0b-1. Managing workloads that run OUTSIDE the cluster — answering Sean's question

> _"how does one manage these types of deployments outside the cluster so that the
> cluster can interact with it if there are issues like restarting the services? and
> that includes both containerized and native deployments?"_

The advice Sean got online — _"just GitOps-manage node-exporter and smartctl-exporter"_ —
is half right. Kubernetes cannot schedule a container onto DSM or TrueNAS. But the
**monitoring** half is already GitOps'd here (`ScrapeConfig` + selector-less
`Service`/`EndpointSlice`, exactly as done for `moonraker-fdm01`). Only the
**deployment** half is manual. Options, honestly ranked:

| Approach                                                                | Verdict                                                     |
| ----------------------------------------------------------------------- | ----------------------------------------------------------- |
| Join the NAS to the cluster as a node                                   | ❌ DSM/TrueNAS SCALE won't tolerate it                      |
| Ansible/Salt from a laptop                                              | ⚠️ push-based, drifts, nobody runs it                       |
| ⭐ Compose file in git + an in-cluster CronJob that applies it over SSH | ✅ reconciled, drift-corrected, works for DSM _and_ TrueNAS |
| Alert-driven remote restart                                             | ⚠️ band-aid — see below                                     |

**Recommended shape.** Both platforms already speak docker-compose — Synology
_Container Manager → Project_, TrueNAS SCALE 24+ _Apps → Custom App (compose)_. So:

1. Keep `compose.yaml` for the exporters in this repo, mounted into a CronJob as a
   ConfigMap.
2. An hourly CronJob in-cluster SSHes to `nas01`/`nas02` and runs
   `docker compose -f - up -d --remove-orphans`. Idempotent, so it is a true
   reconcile loop: edit git → next run converges the NAS. Same pattern as
   `just kube seed-*`, just aimed outward.
3. `restart: unless-stopped` in the compose file is what actually handles crashes.

**On "restart the service from the cluster":** resist it. A cluster-driven remote
restart is a band-aid over a supervision gap, and it needs an SSH key with shell
access to the NAS sitting in the cluster — a much worse blast radius than the problem
it solves. Fix supervision locally (`restart: unless-stopped`, DSM Task Scheduler
boot task, TrueNAS app auto-start); let Prometheus alert when it is genuinely down.

This same CronJob is how **Garage** should be deployed on nas01 (see section A), so
the exporter work and the S3 work share one mechanism rather than two.

- [ ] P1: Build the compose + CronJob reconcile pattern; first target is
      `node-exporter` + `smartctl-exporter` on nas02 (already running, un-managed).
- [ ] P1: Fold in the outstanding nas02 item — DSM Task Scheduler boot task for
      `/usr/local/etc/rc.d/docker-forward-fix.sh` (section G).
- [ ] P2: Reuse for Garage on nas01 once the pool layout is settled.

## A1. STORAGE CAPACITY — cost-effective expansion (raised 2026-08-05)

**Correction to `NAS01-DESIGN-OPTIONS.md`:** it treated 5× 12 TB as available. There
are **5 in total**, but only **ONE is free today** (new, unused RMA replacement). The
other **4× 12 TB and 4× 20 TB are IN USE in nas02** and only free _after_ migration —
which is circular, since migration is what needs the space.

### Real disk economics (Sean's eBay research)

| Size           | Used price         | $/TB       | Notes                            |
| -------------- | ------------------ | ---------- | -------------------------------- |
| 4 TB SATA/SAS  | ~$40               | **$10/TB** | cheapest per TB                  |
| 8 TB           | $100–200           | $12–25/TB  |                                  |
| 12 TB Ironwolf | **>$400 new (US)** | $33/TB     | + shipping + duties — poor value |

- [ ] P0: **Data reduction first — it is cheaper than any disk.** Sean is confident
      there are large duplicates, obsolete app data, old installs, logs.
      Measure `crossseed-data` with `du --count-links=no` (hardlinks inflate `du`).
- [ ] P0: Produce a duplicate/waste report for nas02 before buying anything
- [ ] P1: Costed expansion options. Key insight: **mirrors do not require matched
      sizes across vdevs** — a 2× 4 TB mirror vdev can join a pool of 8/10 TB mirrors.
      So cheap 4 TB pairs at ~$10/TB may beat one 12 TB at $33/TB.
- [ ] P2: Other media on hand — 2.5" SSD (1× 1 TB, 2× 250 GB), older NVMe (128–250 GB).
      Low capacity; likely only useful for pve01 boot redundancy, not bulk.

### Desktop 990 Pro question (needs a decision, not a rush)

4× 2 TB Samsung 990 Pro sit in the desktop. Cannibalising leaves a single 1 TB 980 Pro
with **no redundancy**. Also: enabling the extra M.2 slots drops the RTX 3090 from
x16 to x8. Sean's workloads are inference, streaming w/ AI, video/photo editing.

- [ ] P2: Quantify before touching it — x8 vs x16 impact is small for inference and
      video work, but this trades _certain_ desktop redundancy for _uncertain_ NAS gain
- [ ] P2: Related plan: drop Windows → Ubuntu Studio with ZFS boot

---

## A2. SELL / LIQUIDATE (raised 2026-08-05) — funds the purchases

No budget left this month. Everything below is a candidate.

- [?] P1: **ASRock Rack X570D4U-2L2T + 4× 32 GB DDR4 ECC** (brand new, idle ~~2 yrs).
  Needs a Ryzen Pro (~~$120–150) **and** a rack case Sean does not have.
  **Decision: complete it, or cut losses and sell board+RAM?**
- [?] P1: **Supermicro X9 dual Xeon + 128 GB DDR3 ECC** (the original nas01) — sell?
  DDR3 era; power-hungry; likely low resale but zero ongoing value idle.
- [ ] P1: List old memory + NVMe on eBay/Reddit/Facebook
- [ ] P2: Rank everything by $/effort so the highest-value listings go first

### Purchases needed (priority order)

1. **Second SATADOM** — `boot-pool` is a single device; the only live SPOF
2. Storage capacity — but **only after** the data-reduction exercise
3. 3D printing consumables/parts (see H)
4. _Not yet:_ ConnectX NIC, GPU (T4 ~$800). Neither fixes anything currently broken.

---

## B. Cluster bugs (reported 2026-08-03)

### B.0 RBD `emergency_ro` cascade — ROOT CAUSE FOUND 2026-08-04

Recurred 4 times (Jul 31, Aug 1, Aug 3, Aug 4) because the fix was wrong, not because
the fault kept re-firing.

**Mechanism:** an ext4 journal abort (`ext4_journal_check_start`) from a transient I/O
error flips the filesystem to `emergency_ro`. The mount still _reports_ `rw`:
`/dev/rbd2 on /config type ext4 (rw,...,emergency_ro)` — so it looks fine.
**`kubectl rollout restart` CANNOT clear it.** The CSI driver keeps the device staged
at a **globalmount**; the replacement pod lands on the same node, bind-mounts the same
read-only globalmount, and inherits RO. It looks fixed, then fails again.

**Correct procedure:**

1. Scope it: `for ip in 51..56; do talosctl -n 192.168.42.$ip read /proc/mounts | grep -c emergency_ro; done`
2. Map volumes to apps: extract `pvc-<uuid>`, then
   `kubectl get pv <pv> -o jsonpath='{.spec.claimRef.namespace}/{.spec.claimRef.name}'`
3. **Scale EVERY consumer of that PVC on that node to 0 simultaneously** (shared PVCs
   need all of them, e.g. `netbox` + `netbox-worker`)
4. Wait for full pod termination so `NodeUnstageVolume` runs; confirm the node's
   `emergency_ro` count is **0**
5. Scale back up, then **verify with an actual write**, not pod status

Verified 2026-08-04: all 6 nodes at `emergency_ro=0`; agregarr/sonarr/lidarr all
`WRITE OK`. Note agregarr's data path is `/app/config`, not `/config` — testing the
wrong path produces a false "still read-only".

- [ ] P0: **Add detection.** The trigger rotates out of `dmesg` within ~2 days and Ceph
      returns to `HEALTH_OK`, so post-hoc diagnosis is impossible. Need an alert on
      `emergency_ro` present in any node's `/proc/mounts` (and ideally on
      `EXT4-fs error` in kernel logs) so the next occurrence is caught live with cause.
- [ ] P1: Root cause of the _original_ I/O error is still unknown. Suspicion: RBD
      map/unmap churn from kopiur backup movers on k8s05/k8s06 (the two nodes hit).
      Unproven — needs the detection above to catch it in the act.

- [~] P0: **frigate ↔ cam03 auth failure** — ROOT-CAUSED, needs a change **on the camera**.
  Not a frigate bug: **go2rtc** cannot authenticate upstream, so frigate's ffmpeg
  gets a 404 from the local restream (`rtsp://127.0.0.1:8554/cam03`).
  Proof (from inside the frigate pod, same URL/user/password):
  `cam02 -> h264,2560,1440` · `cam03 -> 401 Unauthorized`.
  All 3 cams share one credential, so the hard reset wiped cam03's `viewer` account.
  **Action (Sean):** recreate user `viewer` on cam03 with the shared password and
  media/RTSP permission — on Dahua-style firmware the account usually must be in the
  right _group_, matching UI fields alone is not always enough.
- [ ] P0: **ROTATE `FRIGATE_RTSP_PASSWORD`** — it was leaked in plaintext into a chat
      transcript on 2026-08-03 (ffprobe echoes the full RTSP URL in its error output).
      Update AKV + the `viewer` account on cam01/02/03.
- [x] P1: **printguard iGPU** — the update had **silently failed**. Container declared
      `resources.claims[gpu]` + `defaultPodOptions.resourceClaims[gpu]`, but no
      `ResourceClaimTemplate` named `printguard` existed → pods unschedulable → Helm
      timed out → **rolled back to the CPU-only spec** while showing `2/2 Running`.
      Fixed by adding the RCT + `intel-gpu-resource-driver` dependency (`06c4038be`).
      Verified: claim `allocated,reserved`, `/dev/dri` → `card0`, `renderD128`.
- [x] P1: **printguard GPU vs CPU — measured.** printguard self-benchmarks at startup:
      | Backend | Result | |---|---|
      | Intel OpenVINO (iGPU) | **234.0 fps** (1 worker) |
      | LiteRT CPU + XNNPACK | **349.8 fps** (2 workers) |
      **CPU wins by ~50 %** and printguard auto-selects it. Expected: k8s01 is an
      **i5-9600T / UHD 630** (24 EU) — a weak iGPU, and small quantised models pay
      per-inference kernel-launch overhead on GPU.
      **Recommendation: leave the GPU claim attached.** Devices are shareable (every
      node advertises 1 device and `drm-exporter` already claims all 6), GPU consumers
      sit on different nodes (plex k8s03, frigate k8s06, dispatcharr k8s04,
      printguard k8s01), so there is no contention — and the startup benchmark will
      automatically switch to GPU if a future model favours it.
- [ ] P2: printguard — Sean tried publishing ports so IP cams could **push** streams;
      the Dahua-knockoff cams appear to have no RTSP-push option. The `mediamtx`
      sidecar already in the pod is the correct receiver for a push model. Confirm
      whether the cams support ONVIF/RTSP push at all; if not, pull + go2rtc restream
      is the right architecture and no port publishing is needed.

---

## C. pve01

- [ ] P0: **Zero drive redundancy.** One NVMe slot was consumed by an NVMe→10GbE SFP+
      adapter (needed to exceed 1 Gbps). Propose a redundancy plan — possibly the
      3× spare 2.5" SATA SSD.
- [ ] P1: Document pve01's current disk/NIC layout in NetBox.

### C.2 pve02 — existing host, commissioning audit outstanding

- [x] P1: Verify actual host presence through the read-only Proxmox MCP's
      explicit `pve02` target. It is an online standalone host, not unpurchased
      hardware. The September NetBox absence report was not current evidence.
- [x] P1: Read-only native host audit confirms a healthy mirrored rpool with no
      known data errors and no failed system units. The `local` directory
      datastore is explicitly disabled, not a failed pool to enable blindly.
      Existing VM disks, boot order and OVS bridge/bond membership were captured.
- [ ] P1: Finish guest installation/address acceptance, WAN carrier, sync-link
      ownership and rollback before commissioning. VM 200 boots its small
      secondary disk rather than its 100 GB main disk and has no saved VM
      checkpoint; its installed-guest state must not be assumed.
- [ ] P2: Reconcile NetBox against the current native host and VM inventory.
      Keep its source-of-truth role without treating old missing records as
      proof that equipment has never been deployed.

---

## C.3 gw02 — firewall HA with CARP + pfSync (raised 2026-09-18)

- [~] P1: **gw02 already exists as stopped VM 200 on pve02.** Inspect its actual
  disks, boot and NIC configuration, unique addresses, isolation and tested
  rollback before starting it. Do not create another clone or assume its
  guest has already been safely commissioned; follow
  [the HA preparation guide](./OPNSENSE-HA-GW02.md).
- [ ] P1: Reconcile current NetBox/native records to the canonical gw01/gw02
      names and logical interfaces; the old `fw01` inventory is historical,
      not a reason to rename a working firewall blindly.
- [~] P1: gw01 already has configured CARP VIPs. Preserve them; the backup's
  unique addresses/priority and actual paired failover remain unverified.
- [ ] P1: Configure **pfSync** so state tables replicate and existing connections
      survive a failover.
- [ ] P1: Dedicated pfSync link between the two units (direct cable or its own
      VLAN) — do not run pfSync over a shared user VLAN.
- [ ] P2: Verify CARP interaction with the actual WAN handoff and account/session
      limits; document what fails over and what must reconnect. Do not assume a
      provider-wide single-session policy or claim WAN HA from a LAN-only test.
- [ ] P2: Verify the current topology and separately approved target deltas
      before HA work. Do not remove working gateway VLANs merely because a
      historical transit-VLAN proposal described that migration.
- [x] P2: Existing gw01 SSH access works with the configured, strictly checked
      identity. Read-only interface/CARP/sync inspection succeeded; no key,
      firewall XML, interface or service change was required.

---

## D. WAN / Bell (8 Gbps not delivered)

- [ ] P0: Bell is contracted for ~8 Gbps; speedtest history shows ~3 Gbps. We have
      demonstrated ≥5 Gbps is achievable, so the ceiling is not purely CPE.
- [ ] P0: **Test upstream of gw01/pve01** to isolate: run iperf/speedtest directly from
      the **MikroTik (`ext01.in.homeops.ca`)** and/or the **XPS-GPON (`192.168.11.1`)**.
- [ ] P1: Read the ONT's OLT-provisioned DBA/T-CONT profile if reachable.
- [ ] P1: Build the evidence pack Sean can take to Bell (charts, methodology, dates).

---

## E. NetBox — single source of truth + automation

Sean's months of prior work were re-imported: images, device types, module types,
expansion slots. Out of date but structurally valuable.

- [ ] P0: Clean up + update the imported data against reality
- [ ] P1: Extend automatic **network** inventory via **Diode** + **netbox-operator**
    - [x] Commission the pinned NetBox plugin, scoped OAuth clients and authenticated
          internal gRPC/auth gateway; deny raw-backend bypass.
    - [x] Enable five-minute read-only SNMP device-fact discovery for the four
          explicitly matched UPS/PDU endpoints, preserving manual placement and names.
    - [ ] Expand field-reviewed collectors beyond those targets. Interface ingestion
          is intentionally disabled for their ambiguous/non-printable identifiers;
          physical cables and NAS/HBA hardware are not inferred by this collector.
- [ ] P1: Evaluate **hardware lifecycle management** plugins
- [ ] P1: Expose NetBox through **MCP** so it is a real-time, single-pane inventory
- [ ] P2: Long-term — drive this backlog from NetBox rather than a markdown file
- [x] netbox-operator fixed (API token restored + `netboxOperatorRestorationHash`
      custom field recreated) — 2026-08-01
- [ ] **P0 (was P1): `API_TOKEN_PEPPERS` is unset, and it blocks creating ANY new API
      token — including from the web UI.** Confirmed 2026-08-09: `Token.save()` calls
      `get_current_pepper()`, which raises `ValueError: API_TOKEN_PEPPERS is not
  defined`. Every existing token is `version=1` (legacy) and keeps working, which
      is why this stayed invisible.
      _Workaround used for the toolhive netbox MCP:_ create a v1 token explicitly —
      `Token(user=u, write_enabled=True, version=1)` via `manage.py shell`.
      _Real fix:_ add key `api_token_peppers` to `netbox-secret` holding JSON with
      integer keys and ≥50-char values, e.g. `{"1": "<50+ random chars>"}`, and
      reference it from NetBox config. Blocked on Azure Key Vault (403) unless done
      via SOPS — `just kube seed-sops-key observability` then a `*.sops.yaml`.
      ⚠️ Losing the pepper invalidates every v2 token minted with it.

---

## F. Fleet consolidation / spare build

Goal Sean stated: get **everything** online and inventoried so we can run as lean as
possible and **sell off surplus**.

- [?] P1: ASRock Rack **X570D4U-2L2T** + **128 GB ECC** idle ~2 years. Needs a CPU and
  a case. Ryzen Pro 5000-series (e.g. **5600G**, ~$120–150) suggested. Spare ATX
  PSUs available.
- [?] P1: Case — mATX rackmount options are poor. Sean is considering a **3U/4U** that
  fits a spare **360 mm AIO**, with room for more HDDs/GPUs later.
- [ ] P2: Decide whether this box becomes a second NAS, a second PVE node, or is sold.
- [ ] P2: Produce a sell/keep list once inventory is complete.

### F.2 Raspberry Pi dev environment — boot staged, nodes not installed

Verified via NetBox 2026-09-18: **PI Rack** (device id 72) is a UCTRONICS
_Pi Rack Pro for Raspberry Pi 4B_, 4-bay hot-swap chassis with SSD storage,
site Home, role Blade Chassis. All four bays are populated:

| Bay | Device | NetBox id |
| --- | ------ | --------- |
| 1   | `pi01` | 77        |
| 2   | `pi02` | 78        |
| 3   | `pi03` | 79        |
| 4   | `pi04` | 80        |

Each Pi has a **SATA SSD attached over USB**. Sean's stated goal: use these as a
**dev/test Kubernetes environment** so changes are not tried out on the
production cluster.

- [x] P1: Restore routed TFTP transport. ARM64 and x86 UEFI transfers are
      byte-verified, with `tftp-single-port` retained. Four scoped public
      Pi firmware/Talos bundles are staged on the existing PVC; no NAS export
      migration is needed for this path. This is not proof of a Pi boot.
- [x] P1: Pin Talos v1.14.5 with `rpi_generic`/`sbc-raspberrypi` v0.2.2 and
      separate private PKI/templates. See the [boot guide](NETBOOT-PXE.md) and
      [lab helper](../labs/raspberry-pi/lab.py); no machine secrets are served.
- [ ] P1: Prove the first identified Pi's real maintenance boot. Native firmware,
      read-only KVM USB and boot-input recovery attempts did not produce a
      Talos API. Boot pi01 from the prepared native image using a separate,
      confirmed-empty USB stick of at least 4GB, not its SATA SSD.
- [ ] P1: Inspect exact SSD model/serial/filesystem evidence before installation.
      Pi04's desktop occupies its USB SATA SSD and remains preserved.
- [ ] P1: Confirm each board's EEPROM/boot order. Pi04 is current but its
      `0xf41` order is SD/USB/repeat, without Ethernet; do not make a global
      DHCP or network-first override to compensate.
- [x] P2: Prepare an isolated three-control-plane/one-worker topology. Observed
      RAM is 4GB on pi01/pi02/pi04 and 2GB on pi03; verify actual maintenance
      hardware and workload headroom before commissioning.
- [ ] P2: Decide lab Flux ownership after commissioning. Preparation is outside
      production discovery under `labs/raspberry-pi`; no production bootstrap
      or integration has been performed.
- [ ] P2: Extend the existing NetBox Pi4B/IP/wired-interface records with measured
      SSD identities. Reconcile stale cable/port records against live observations,
      rather than treating inventory status as boot evidence.
- [ ] P2: Prove the remaining pre-OS network path. Reserved VLAN42 addresses are
      known and pi04's live attribution/SSH identity is verified; pi01–pi03
      have no observed DHCP/boot/API traffic. Investigate board boot/physical
      state before changing protected switch or gateway configuration.

---

## G. Standing infrastructure work

### 🚨 CrowdSec banned k8s06 and stopped it booting — ROOT CAUSED + FIXED 2026-08-15

**A Kubernetes node's normal traffic looks like a port scan to CrowdSec.**

```
cscli decisions list --ip 192.168.42.56
450611 | crowdsec | Ip:192.168.42.56 | firewallservices/pf-scan-multi_ports | ban | 23 events | 4h
```

`192.168.42.56` was the **only** RFC1918 address in `<crowdsec_blocklists>` (14,911 entries).
pf rule `@17 block drop out quick inet from any to <crowdsec_blocklists>` then dropped
every **reply** to it. Result: k8s06 could send but never receive.

Symptom chain: no DNS replies → can't resolve `k8s.in.homeops.ca` →
`k8s.StaticEndpointController` fails → apid + kubelet never start → node stuck at
`STAGE: Booting`, `talosctl` refused. It also fenced the kernel RBD client, which
took mon.i out of quorum and left 78 pods stuck.

**Self-sustaining**: a booting node retries DNS/NTP hard and fans out across many
ports, which is exactly what re-triggers `pf-scan-multi_ports`. Survived two
reboots, a PDU power-cycle, and a switch LAG reset.

Why it took a while — every "obvious" cause was ruled out first:

| Checked                    | Result                                                                     |
| -------------------------- | -------------------------------------------------------------------------- |
| Switch ports 1/2/8 + 2/2/8 | Up 10G, **0 errors**, config identical to k8s05                            |
| ARP / duplicate IP         | clean; gw01 even answers k8s06's ARP normally                              |
| Destination MAC            | correct CARP MAC `00:00:5e:00:01:2a`                                       |
| MTU                        | 1500 everywhere                                                            |
| Talos node template        | identical to k8s05                                                         |
| unbound ACL / listen       | `0.0.0.0/0 allow`, owns `*:53`; BIND not running                           |
| unbound rate limiting      | `num.queries_ip_ratelimited=0`                                             |
| `pflog0`                   | **0 packets** — the block rule has no `log`, which is why it was invisible |

The tell was `pfctl -s state` = **0 states** for the host while tcpdump showed its
packets arriving: pf was dropping silently, outbound.

**Fixed:**

1. `cscli decisions delete --ip 192.168.42.56` + `pfctl -t crowdsec_blocklists -T delete …`
   → node booted immediately, Ceph back to HEALTH_OK with 6/6 OSDs.
2. Installed `infrastructure/opnsense/crowdsec/rfc1918-allowlist.yaml` to
   `/usr/local/etc/crowdsec/parsers/s02-enrich/` on gw01 (10/8, 172.16/12, 192.168/16).
   `service crowdsec reload` → "Configuration test OK".
   **Rollback:** delete that file and reload crowdsec.

- [ ] P1: check whether other internal hosts have been silently banned over time —
      `cscli decisions list | grep -E '192\.168\.|10\.|172\.'`.
- [ ] P2: enable `log` on the CrowdSec pf block rule so future bans are visible in
      the firewall log instead of being silent.
- [ ] P2: this allowlist lives only on gw01. Fold it into whatever config-management
      covers OPNsense so a restore does not lose it.

### � Kopia repository needs maintenance (found 2026-08-09)

Every kopiur mover run is printing this before it does anything else:

```
Found too many index blobs (6388), this may result in degraded performance.
Please ensure periodic repository maintenance is enabled or run 'kopia maintenance'.
```

6,388 index blobs on the `nas02` ClusterRepository. This is not specific to one
app — it slows **every** backup and restore in the cluster, and it grows. Kopia
normally compacts indexes during scheduled maintenance, so either maintenance was
never enabled on this repository or its owner never runs.

- [ ] P1: check `kopia maintenance info` on the repo; enable full+quick maintenance
      with an owner that actually runs (a CronJob if kopiur does not own it).
- [ ] P2: fold this into the nas02 → nas01 migration — do not carry 6k index blobs
      across to the new repository.

### �💸 Azure credit exhaustion — MEASURED 2026-08-09

The VS-Enterprise credit is ~$150/mo. Actual spend 2026-07-10 → 08-09 was
**$238.35**, which disabled the subscription → Key Vault 403 → 84 ExternalSecrets
stopped syncing → the `wait: true` cascade → 47 alerts.

| Meter                                                    | 30d         | Owner                    |
| -------------------------------------------------------- | ----------- | ------------------------ |
| Azure Monitor :: **Standard Web Test Execution**         | **$128.53** | agent-created synthetics |
| Storage :: **LRS List and Create Container Operations**  | **$87.96**  | nas02 → Azure Blob       |
| Bandwidth :: Standard Data Transfer Out                  | $10.86      |                          |
| Azure Monitor :: Alerts Metric Monitored                 | $3.00       |                          |
| Metrics Export / Log ingestion / Key Vault ops / storage | $8.00       |                          |
| **TOTAL**                                                | **$238.35** |                          |

Check any time with `just infra azure-cost`.

**Driver 1 — synthetic web tests ($128.53). FIXED in git, deploy after reset.**
7 endpoints × 4 locations × every 300 s = **8,064 executions/day**. Standard web
tests bill _per execution_. Now 2 locations × 900 s = **1,344/day (−83 %)**, plus
`workspaceCapping.dailyQuotaGb` (was `-1` — literally no cap, which is what let it
run away), App Insights retention 90 → 30 d, and a PT15M alert window.
⚠️ Subscription is `ReadOnlyDisabledSubscription` until the credit resets, so
`just infra azure-synthetic-deploy` must be run **after Friday**.

**Driver 2 — nas02 is enumerating Azure Blob in a loop ($87.96). NEEDS SEAN.**
Evidence:

```
storage account   synobackupstoresean1  (rg-synology-backups)
blob transactions 2,266,131 in 7 days   (homeopstalos: 259, cloudshell: 1)
by API (3 days)   ListBlobs 438,109 | GetBlob 2 | GetBlobProperties 1
source            192.168.42.10 (nas02) -> 57.150.1.33:443
                  = synobackupstoresean1.blob.core.windows.net
socket state      all TIME_WAIT -> rapid connect/request/close churn
```

**146,000 ListBlobs/day and essentially zero data transfer** — it is scanning, not
backing up. Paying ~$88/month for nothing. The account is disabled right now so it
is quiet, but **it will resume the moment the credit resets**.

**IDENTIFIED 2026-08-15.** It is **Cloud Sync**, not Hyper Backup:

```
process        13810/syno-cloud-syncd   (126 ESTABLISHED conns to 57.150.1.33)
config.sqlite  connection_table id=2
task_name      "Azure - Sean Personal"
client_type    27 (Azure Blob)   account synobackupstoresean1   container cloudsync
history        20,000 actions in 24h, no data transferred
```

It **resumed the instant the credit reset** — blob transactions went 0/day while the
account was disabled to **~500,000/day** on 2026-08-15 (91k–139k per 6h block).
That is _higher_ than the 146k/day measured in July.

- [ ] **P0 (Sean, 2 clicks): DSM on nas02 → Cloud Sync → task "Azure - Sean
      Personal" → Pause (or delete).** It transfers nothing and is pure scan
      churn. Fully reversible. I did not do it myself because stopping the
      Cloud Sync _package_ would also stop the Dropbox task (connection id 7),
      and there is no safe per-task CLI.
- [ ] P0: once identified — either fix the schedule/state or delete it. nas02 is
      being retired to nas01 anyway, so deleting is probably right.
- [ ] P1: after Friday, add a **subscription budget alert** at $100 and $130 so
      this can never silently exhaust again (needs write access; blocked now).

### Secret store — plan of record (decided 2026-08-09)

**Two layers, not one.** "The backup until Friday" is not just SOPS:

| Layer                  | Purpose                                      | Status                         |
| ---------------------- | -------------------------------------------- | ------------------------------ |
| SOPS/age               | create **new** secrets while Azure is 403    | ✅ working                     |
| Nightly backup CronJob | age-encrypted dump of all 84 to a kopiur PVC | ✅ proven (84 secrets, 160 KB) |
| Azure Key Vault        | the 84 existing secrets                      | ⛔ 403 until Friday            |

**Azure stays** (it is credit-funded, and the cost is now understood — see above).
Bitwarden Secrets Manager becomes a **second, independent store**, not a replacement.

> ⚠️ **Vaultwarden cannot do this.** Vaultwarden implements the _Password Manager_
> API only; it does **not** implement Bitwarden **Secrets Manager**, so ESO's
> native `bitwardensecretsmanager` provider cannot talk to it. If the goal is a
> fully self-hosted second store, the real options are:
> (a) ESO **webhook** provider in front of a `bw` CLI container against Vaultwarden
> — this is the Home-Operations Discord approach; no auth on the serve API, so
> it needs a NetworkPolicy;
> (b) **Infisical** or **OpenBao**, both of which have first-class ESO providers
> and can run in-cluster;
> (c) Bitwarden Secrets Manager **cloud** free tier (below) — least work.

**Bitwarden Secrets Manager (cloud) — after Friday.**

Verified facts (don't re-research these):

- Secrets Manager is a **different product from Password Manager**. The $20/yr
  Premium does **not** include it. It doesn't need to — the **free tier is
  sufficient**: unlimited secrets, up to 3 machine accounts, projects. It does
  require creating a (free) _organization_.
- ESO ships a native `bitwardensecretsmanager` provider.
- ⚠️ It needs a **second service**, `bitwarden-sdk-server` — the Bitwarden Rust SDK
  is ~150 MB and needs CGO, so ESO wraps it behind a small REST service. It is a
  dependency in the ESO chart: `--set bitwarden-sdk-server.enabled=true`.
- ⚠️ That service **must serve HTTPS**, so it needs a cert-manager certificate and
  the `caBundle` pasted into the SecretStore. This is the real added complexity
  versus Azure — budget for it.
- A SecretStore is **1 store == 1 organization/project**.
- ⚠️ `dataFrom.find` is broken upstream ([ESO #6550]) — it ignores
  `name.regexp`/`tags`/`path` and returns every org secret keyed by UUID. Avoid it.
  `dataFrom.extract` and explicit `data[]` are unaffected.
- The machine-account token is itself a k8s Secret → chicken-and-egg → **SOPS**
  covers the bootstrap.

**Why the migration is tractable.** The repo uses ~40 distinct Key Vault keys, each
a JSON blob, consumed by `dataFrom.extract`; only 3 ExternalSecrets use explicit
`data[].remoteRef`. Bitwarden stores flat string values and ESO's `extract` parses
a JSON _value_, so one Bitwarden secret per KV key with the identical JSON body is
a 1:1 mapping. The repo change is then a single `secretStoreRef.name` swap.

**Why wait for Friday.** Migration needs the _source_ JSON blobs out of Key Vault.
The escrow holds the **rendered** Secrets, not the KV blobs, so doing it now means
hand-reconstructing 40 JSON documents — slow and easy to get wrong. Friday: Azure
returns → dump the blobs → push to Bitwarden → flip the store ref → decommission.

- [ ] P1: Friday — create the Bitwarden org + `homeops` project + machine account.
- [ ] P1: Enable `bitwarden-sdk-server` in the ESO HelmRelease + cert-manager cert.
- [ ] P1: SOPS-encrypt the machine-account token as the bootstrap credential.
- [ ] P1: Script the KV→Bitwarden blob copy, then swap `secretStoreRef.name`.
- [ ] P2: Keep Azure as a warm second store for a couple of weeks, then retire.

[ESO #6550]: https://github.com/external-secrets/external-secrets/issues/6550

### ⚠️ ROLL-BACK OWED: homeops-runner GitHub App scope creep (2026-08-08)

While Azure Key Vault was disabled by the spend cap, Renovate and `tag.yaml` could
no longer fetch the `github-bot` App credentials from Key Vault. The **only** App
credential still recoverable was the one in the cluster — `home-ops-runner-secret`,
client id `Iv23liAXhB7wOa7IDFhY` — which exists to register **ARC runners**, not to
push code. It was reused as an expedient, and then granted extra permissions to
make Renovate work.

**This is scope creep that must be undone.** `homeops-runner` now holds
`contents: write` on the repo, so a compromised runner can push to `main`.
Registering runners and pushing dependency updates should not share an identity.

- [ ] P1: Restore Key Vault access (or migrate ESO), retrieve the original
      `github-bot` App credentials, and point `BOT_APP_CLIENT_ID` /
      `BOT_APP_PRIVATE_KEY` back at that App
- [ ] P1: Revoke the added permissions from `homeops-runner` — at minimum
      `contents: write`, `pull-requests: write`, `issues: write` — leaving only what
      ARC actually needs
- [ ] P2: If the original App is unrecoverable, register a dedicated Renovate App
      rather than leaving the runner App dual-purpose

> Repo secrets are write-only in the GitHub UI, so the current values cannot be read
> back. They are held at `~/secrets-escrow/github-app-repo-secrets.txt` (perms 600).

- [ ] P0: Deep full-infrastructure health sweep (go wide across supporting infra AND
      deep into each app) — Sean wants issues found before he finds them
- [ ] P1: Audit/propose MCP servers (Proxmox, MikroTik, GPON, TrueNAS, Synology,
      Supermicro BMC/IPMI, NetBox, Spoolman, Klipper/Mainsail, Cloudflare, Azure,
      GitHub, Talos, memory/RAG) — reduce firefighting, enable proactive work
- [ ] P1: NFS 4.2 + optimizations — can be scoped per-PV via `spec.mountOptions`
      (does NOT have to wait for the whole nas02→nas01 migration)
- [ ] P1: Radar: 5 open issues, large warning-event volume — drive to zero
- [ ] P2: gw02 deployment strategy — clone gw01 config (interfaces/rules must match for
      CARP/pfsync) without the painful manual console bootstrap
- [ ] P2: Omada adoption end-to-end verification (VLAN99 path proven; adoption untested)
- [ ] P2: Identity: one-pane identity lifecycle (users, groups, systems, devices, SSH,
      RADIUS, MFA, OAuth). Authentik CE + operator/native-blueprint target approved;
      staged migration tracked in [#4738](https://github.com/osnabrugge/home-ops/issues/4738).

---

## I. Apps / identity / home-automation (raised 2026-08-05)

### I1. Omada — still cannot adopt devices

- [ ] P0: Migration from nas02 (`oc01`) blocked: **no device adoption**.
      Strongly suspected to be the **VLAN1 tagging fault (§A0)**, not an Omada bug —
      controller has `net1` on VLAN1 (192.168.0.30) which is exactly the broken VLAN.
- [ ] P1: Options: (a) fix VLAN1, (b) add a VLAN99 interface on the local switch,
      (c) **abandon VLAN1** and adopt over an explicitly-tagged VLAN.

### I2. Identity — Authentik migration approved, cutovers pending

- [ ] P0: [#4738](https://github.com/osnabrugge/home-ops/issues/4738): migrate from
      Authelia to Authentik CE, with authentik-operator for supported OAuth2/proxy
      apps and native blueprints for identities and other protocols. Staged
      rollout was authorized on 2026-10-27; human consumer cutovers remain gated.
- [x] Native blueprint foundation and compatible application operator are deployed.
      The private OIDC canary passed normal login/consent, PKCE, token validation,
      denied-principal evaluation and periodic drift repair.
- [x] Unpackerr v1 uses a new operator-managed, group-gated internal proxy for
      read-only insights; real backend/metrics/WebSocket/network-boundary and
      backed-state recovery tests pass. No local UI account was added.
- [ ] P0: Human identity/MFA/recovery mapping, then existing consumers one at a
      time. Grafana has a real Generic OAuth account to preserve; do not use
      email-only auto-linking. Preserve IDs, roles, secrets and break-glass access.
- [ ] P1: Retire Authelia only after all consumer gates and a reversible observation
      period pass. Retain its database/credentials/backup; assess LLDAP consumers
      separately before any directory retirement.
- Motivating pain: the IP cameras have no copy/paste, so any password rotation is
  manual and error-prone (§I3). Centralised identity directly reduces that pain.

### I3. Camera credentials + frigate/cam03

- [ ] P0: **Rotate `FRIGATE_RTSP_PASSWORD`** — leaked in a chat transcript 2026-08-03
      by ffprobe echoing the RTSP URL on error. **Identify the exact AKV secret name**
      (ExternalSecret `frigate` → key used for `FRIGATE_RTSP_PASSWORD`).
- [ ] P0: **cam03 still fails even after Sean set a matching password on all 3 accounts.**
      Earlier proof: cam02 `h264,2560,1440` vs cam03 `401 Unauthorized`, same URL/user.
      Next checks: is `viewer` in the right _group/role_ on cam03; does the Dahua-clone
      firmware use separate "ONVIF user" vs "system user" tables; is there a leading/
      trailing space or a char the camera silently truncates (no copy/paste = high risk).

### I4. Matter / Thread

- [ ] P1: `matter-server` not set up and not connected to **OTBR01**.

---

## J. 3D printing + AI/MCP integration (raised 2026-08-05)

Real, blocking pain — Sean cannot print anything beyond PLA (HT-PLA-GF works well).

### J1. ABS/ASA first-layer adhesion failure — ROOT CAUSED 2026-08-09

**The BTT Eddy's thermal drift compensation was never calibrated.** Read live from
fdm02 (the SV08) — `printer/objects/query?temperature_probe btt_eddy`:

```json
{
    "temperature": 37.8,
    "calibration_temp": 39.686469,
    "max_validation_temp": 60.0,
    "drift_calibration_min_temp": 0.0,
    "estimated_expansion": 0,
    "compensation_enabled": false
}
```

`compensation_enabled: false` and no `drift_calibration` polynomial in
`[temperature_probe btt_eddy]`. `PROBE_EDDY_CURRENT_CALIBRATE` was run (the
`calibrate:` table is populated) but `TEMPERATURE_PROBE_CALIBRATE` never was.

**Why this is exactly the observed symptom.** An LDC1612 eddy coil's inductance
drifts with its own temperature. The probe was calibrated at **39.7 °C**:

| Filament | Bed        | Probe soak | Drift      | Result                    |
| -------- | ---------- | ---------- | ---------- | ------------------------- |
| PLA      | 60 °C      | ~45 °C     | small      | sticks                    |
| ABS      | **105 °C** | 70–90 °C   | 0.1–0.3 mm | **nozzle parks too high** |

It is a _first-layer gap_ fault, not a heat/chemistry fault. That is why bed
105 °C, heat-soaking, a big brim, a very slow first layer, hairspray, the stock
PEI, and the BIQU Glacier all changed nothing — and, decisively, why **the hottest
band of a temp tower also failed**: nozzle temperature cannot fix a gap.

**Fix (~20 min, on the printer console):**

```gcode
G28
TEMPERATURE_PROBE_CALIBRATE PROBE=btt_eddy TARGET=80 STEP=3
; let it run - it soaks the probe and samples as it climbs, then:
SAVE_CONFIG
```

Then re-verify: `compensation_enabled` must read `true` and
`estimated_expansion` must be non-zero once warm. Also raise
`max_validation_temp` in `[temperature_probe btt_eddy]` from `60.0` — the probe
will exceed that during an ABS print and Klipper will complain.

Afterwards, **re-run the bed mesh hot** (bed at 105 °C, soaked 15 min). The
current `default` mesh spans **0.304 mm** (dished: centre ~0.14, corners
0.36–0.44) and was probed cold, so it bakes the uncompensated error in:

```
min +0.131  max +0.435  range 0.304 mm   (15x15, bicubic, mesh 15,18 -> 335,335)
```

Only after that is it worth revisiting plate prep, enclosure or ASA-vs-ABS.

- [ ] P0: run `TEMPERATURE_PROBE_CALIBRATE`, `SAVE_CONFIG`, re-mesh hot, test print.
- [ ] P1: plate prep is still worth doing once (hot water + dish soap, not IPA —
      IPA smears mould release rather than removing it).
- [ ] P1: ASA over ABS for less warp; PETG covers many use cases and is far easier.
- [ ] P2: Ram3n graphite bed, chamber thermistor, insulation, exhaust into the
      AC Infinity 6". These help _later_; they were never the blocker.
- ⚠️ Safety: ABS/ASA emit styrene + UFPs. Enclosing concentrates them — vent
  outside or run activated carbon before sealing the chamber.

### J2. CAD / modelling capability gap

> ⏰ **Deadline: grandmother's birthday, ~2 weeks from 2026-08-09.**
> **Decouple the gift from the ABS problem — print the bezel in PLA or PETG.**
> It is an indoor picture frame; it will never see heat or load. Do not let a
> calibration project hold a birthday hostage.

**Do not try to edit the downloaded STL.** This is the thing that has been making
Onshape feel impossible. Onshape imports an STL as a _mesh_, not a parametric solid —
you cannot grab a face and change a dimension, and mesh→BRep conversion on a model
like this produces garbage. Everyone who says "just import it" has not tried it.

**Re-model the bezel instead.** For [model 1588842](https://www.printables.com/model/1588842-e-ink-digital-picture-frame)
the part is genuinely simple geometry — a plate, a window, a recessed pocket, and a
lip — and modelling it from scratch is _faster_ than fighting the mesh, and stays
editable when the next screen changes.

Measure first (calipers, write them down):

| Value                               | Why                     |
| ----------------------------------- | ----------------------- |
| IKEA frame inner opening W × H      | sets the plate outline  |
| Screen **active area** W × H        | sets the window cut-out |
| Screen **module/PCB outline** W × H | sets the pocket         |
| Screen module thickness             | pocket depth            |
| Ribbon cable exit position + width  | escape slot             |

Then, in Onshape — Variable Studio first, so refitting is one number:

```
#frame_w = 150 mm     #screen_w = 120 mm     #lip = 2 mm
#frame_h = 200 mm     #screen_h = 90 mm      #fit = 0.35 mm
#plate_t = 3 mm       #screen_t = 2.5 mm
```

1. Part Studio → sketch on Top plane → **centre-point rectangle** `#frame_w × #frame_h`
   → Extrude `#plate_t`.
2. Sketch on the top face → centre-point rectangle `#screen_w × #screen_h`
   → **Extrude / Remove / Through all**. That is the window.
3. Sketch on the top face → centre-point rectangle
   `(#screen_w + 2*#lip + #fit) × (#screen_h + 2*#lip + #fit)`
   → **Extrude / Remove**, depth `#screen_t`. That is the pocket the screen drops into.

**The "ridge" in the original is just step 2 being smaller than step 3** — the leftover
material between window and pocket is the lip that overlaps the screen bezel and hides
its edge. Keep `#lip` ≥ 1.5 mm or it snaps.

4. Sketch on the pocket floor → slot for the ribbon → Remove / Through all.
5. Optional: `#fit` of 0.3–0.4 mm total is right for FDM; print a 20 mm test square of
   just the pocket corner before committing to a 3-hour print.

- [ ] P0: measure the frame + screen, build the parametric bezel above, test-fit the
      pocket corner, print the real one **in PLA/PETG**.
- [ ] P1: Onshape free tier makes documents **public** — fine for a remix of a
      published model, but never put anything private in it.
- [ ] P2: Evaluate free/cheap options honestly: Onshape (free = public), FreeCAD
      (capable, steep), Plasticity (cheap, not parametric), OpenSCAD (code-driven —
      arguably the best fit for a parametric bezel if code feels easier than sketching).
- [ ] P2: The toolhive `printer` MCP exposes `get_stl_info`, `scale_stl`, `rotate_stl`,
      `translate_stl`, `modify_stl_section` and `generate_stl_visualization` — enough to
      measure and sanity-check the downloaded STL without opening any CAD at all.

### J3. Print ecosystem / MCP

- [x] MCP integration for the print stack — `printer` MCP live at mcp-printer.homeops.ca (2026-08-09)
      Spoolman, printguard. Would let filament, print state and failures surface
      alongside the rest of the estate.
- [ ] P2: Anycubic Kobra 2 (lightly modified) is offline. Deliberately deferred until
      ABS/ASA prints reliably on the SV08.

---

## K. CI / onedr0p parity (raised 2026-09-30)

### K1. Claude Renovate Review without a Claude subscription — VIABLE via Azure

onedr0p runs `.github/workflows/claude-renovate-review.yaml`, which reviews every
`renovate/*` PR. Its only subscription-bound input is `claude_code_oauth_token`
(Claude Pro/Max, ~$30/mo USD). `anthropics/claude-code-action` also accepts
**Microsoft Foundry**, so the same workflow runs on the Azure subscription we
already pay for — no Claude subscription, no LiteLLM, no Copilot ToS grey area.

- [ ] P1: Create an Azure AI Foundry resource in `rg-homeops-prod` and request
      access to a Claude model (start with `claude-sonnet-4-5`, cheaper than Opus
      for diff review)
- [ ] P1: Register a federated credential (OIDC) on an Entra app for
      `repo:osnabrugge/home-ops` so Actions authenticates with **no stored secret** —
      same Workload Identity pattern owed to ESO (see G, Azure credential rotation)
- [ ] P1: Port onedr0p's workflow, swapping the auth block:
      `yaml
    - uses: azure/login@v2
      with:
      client-id: ${{ secrets.AZURE_CLIENT_ID }}
      tenant-id: ${{ secrets.AZURE_TENANT_ID }}
      subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
    - uses: anthropics/claude-code-action@v1
      with:
      use_foundry: "true"
      claude_args: --model claude-sonnet-4-5
      env:
      ANTHROPIC_FOUNDRY_BASE_URL: https://<resource>.services.ai.azure.com
      `
      `permissions: id-token: write` is required. Foundry/Bedrock/Vertex are
      **OIDC-only** — an API key will not work.
- [ ] P1: We use a GitHub App (`homeops-runner`) rather than 1Password + `bot-ross`;
      reuse it for `permission-pull-requests: write` instead of adding 1Password
- [ ] P2: Cap spend — Azure budget alert on the Foundry resource. Credit exhaustion
      has bitten before (see G, "Azure credit exhaustion — MEASURED 2026-08-09")
- [?] Decision: Sonnet vs Opus per PR. Opus is materially dearer; Renovate diffs are
  small and mostly mechanical

**Rejected approach (documented so it is not retried):** routing a GitHub Copilot
subscription through LiteLLM. It would not help Actions anyway — GitHub-hosted
runners cannot reach a LAN proxy, so it would need a self-hosted runner or a
publicly exposed proxy — and using the Copilot subscription as a general-purpose
API for automation is outside what that licence permits.

### K2. onedr0p divergence audit — OWED

Sean's standing preference is to track `onedr0p/home-ops` patterns; the two have
drifted and no structured comparison has ever been produced.

- [ ] P1: Diff repo structure against `/home/sean/projects/talos/onedr0p/home-ops`
      and produce a table: same / intentionally different / drifted-by-accident
- [ ] P2: For each accidental drift, either adopt upstream or record _why_ we differ

### K3. Talos sysctl for granian worker respawn (raised 2026-09-30)

NetBox's granian warns on startup: `net.ipv4.tcp_migrate_req` is not enabled, so
queued connections may reset when a worker respawns (now every 12h — see the
NetBox OOM fix). Needs a Talos machine-config sysctl, so it should ride along with
the next Talos upgrade rather than causing its own reboot.

- [ ] P2: Add `net.ipv4.tcp_migrate_req: "1"` to the Talos machine config and apply
      during the next Talos node-reboot window

---

## H. Legacy items (pre-2026-08, triage before trusting)

Much of the section below predates the kopiur migration and the app rebuilds; several
entries are stale (e.g. `volsync-system/kopia` no longer exists). Re-verify before
acting on any of it.

## Current Priority (legacy)

- [ ] P0: Open PR for smtp-relay LOGIN fix and merge after review
- [ ] P0: Verify Flux reconciles smtp-relay with no drift after merge
- [ ] P0: Confirm test mail headers in mailbox for latest Seerr notification (SPF/DKIM/DMARC, relay path)

## User-Directed Priority Queue (2026-04-14)

- [ ] P0: Migrate beets workload and data from NAS02 (new app onboarding required)
- [ ] P0: Migrate lidarr workload and data from NAS02 (new app onboarding required)
- [ ] P0: Migrate stash workload and data from NAS02 (new app onboarding required)
- [ ] P0: Migrate whisparr workload and data from NAS02 (new app onboarding required)
- [ ] P0: Migrate unpackerr workload and data from NAS02 (manifest already present)
- [ ] P0: Restore and stabilize home-assistant workload in cluster
- [ ] P0: Restore and stabilize zigbee2mqtt workload in cluster (`zigbee` app)

### External Access Test Policy

- [ ] P0: Validate internal and external access for apps that use Plex auth.
- [ ] P1: Defer external strategy changes for non-Plex-auth apps pending architecture decision.
- [ ] P1: Capture per-app validation status (internal OK, external OK, auth flow OK).

## Cluster Optimization

- [ ] P1: Baseline cluster resource usage (CPU, memory, disk, network) and identify top 10 noisy workloads
- [ ] P1: Right-size requests/limits for default namespace media apps using 7-day metrics
- [ ] P1: Review startup/liveness/readiness probes for long-starting apps and reduce false restart loops
- [ ] P2: Revisit Talos NFS tuning after NAS migration and move `nfsvers=4.1` to `4.2` when safe

Reference:

- [talos/machineconfig.yaml.j2](talos/machineconfig.yaml.j2)

## NAS02 Dependency Migration

Apps currently referencing `nas02.in.homeops.ca` in manifests:

- [ ] P1: bazarr
- [ ] P1: plex
- [ ] P1: qbittorrent
- [ ] P1: qui
- [ ] P1: radarr
- [ ] P1: sabnzbd
- [ ] P1: seasonpackerr
- [ ] P1: slskd
- [ ] P1: sonarr
- [ ] P1: unpackerr
- [ ] P1: volsync-system (kopia + replication)

Apps requested for migration but not yet present under `kubernetes/apps/default`:

- [ ] P0: beets (create app skeleton + secret model + storage plan)
- [ ] P0: lidarr (create app skeleton + secret model + storage plan)
- [ ] P0: stash (create app skeleton + secret model + storage plan)
- [ ] P0: whisparr (create app skeleton + secret model + storage plan)

Migration checklist per app:

- [ ] Confirm destination storage class and capacity
- [ ] Snapshot and restore plan validated (VolSync/Kopia)
- [ ] Cutover window defined and rollback documented
- [ ] Post-cutover functional test completed
- [ ] Old NAS02 mount references removed from manifest

## App Health Validation Sweep

- [ ] P1: Build a scripted health sweep for all apps in `kubernetes/apps/default`
- [ ] P1: Verify each app endpoint responds and each workload is `Ready` with no crash loops
- [ ] P1: Capture and triage failing probes in a single report

### In-cluster health-sweep CronJob that files a GitHub issue (designed 2026-06-21, NOT yet built)

There is currently **no** in-cluster cronjob — only `just kubernetes health-sweep` (local,
manual, `scripts/health-sweep.sh`). To make findings surface automatically:

- CronJob (daily) in `observability` running the sweep + a resource right-sizing check
  (OOM-risk: peak >85% of limit; over-provisioned: request >2x 7d peak) via Prometheus.
- Read-only cluster RBAC (ServiceAccount: get/list pods, events, deploy/sts; no secrets).
- Opens/updates ONE deduplicated GitHub issue on `osnabrugge/home-ops` (search by a fixed
  marker label/title, PATCH if open else POST) so it doesn't spam.
- **BLOCKER (needs user decision):** a GitHub credential. Options: reuse the
  `actions-runner-system` GitHub App (needs app id + installation token minting in the job)
  OR a dedicated fine-grained PAT in AKV (`GITHUB_HEALTHSWEEP_PAT`, issues:write on the repo)
  surfaced via ExternalSecret. Pick one, then wire the CronJob + RBAC + ExternalSecret.
- [ ] P1: Add/adjust missing probes where needed

### First Sweep Findings (2026-04-14)

- [ ] P0: Fix `default/zigbee` CrashLoopBackOff (startup probe connect refused)
- [ ] P0: Fix `volsync-system/kopia` CrashLoopBackOff (readiness probe connection refused)
- [ ] P1: Fix `observability/blackbox-exporter-vpn` sandbox/network failure (`macvlan` link not found)
- [ ] P1: Investigate `network/unbound-dns` high restart count and `external-dns` back-off
- [ ] P1: Resolve missing `ClusterSecretStore onepassword` used by `network/homeops-ca-tls` push/external secret
- [ ] P2: Investigate KEDA scaler warnings for `zigbee` and `zwave` metrics retrieval

### App Recovery Focus

- [x] P0: home-assistant restored (Flux unsuspended and deployment healthy)
- [ ] P0: zigbee2mqtt not running (`zigbee` CrashLoopBackOff)
- [ ] P0: zigbee2mqtt coordinator endpoint unreachable from pod (`ETIMEDOUT 192.168.70.37:6638`)

Runbook references:

- [docs/REBUILD-RUNBOOK.md](docs/REBUILD-RUNBOOK.md)
- [docs/REMOTE-MEDIA-RUNBOOK.md](docs/REMOTE-MEDIA-RUNBOOK.md)

## Bootstrap/Infra Preconditions

- [ ] P1: Verify BGP neighbor health and LB route propagation before major maintenance
- [ ] P1: Verify AKV auth and ExternalSecrets sync before maintenance windows
- [ ] P1: Verify Cloudflare tunnel readiness before and after network changes

Reference:

- [kubernetes/apps/kube-system/cilium/README.md](kubernetes/apps/kube-system/cilium/README.md)

## Suggested Execution Order

1. Merge smtp-relay PR and confirm post-merge Flux state.
2. Run app health sweep and produce failures list.
3. Execute NAS02 migration in small batches (2-3 apps at a time).
4. Apply optimization changes after migration baseline stabilizes.
5. Flip Talos NFS version to 4.2 only after NAS migration is complete.
