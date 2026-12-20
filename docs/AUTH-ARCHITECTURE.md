# Centralized Authentication Architecture

## Start here: one target, an unfinished migration

**The human-login target is Authentik CE. Authelia is a legacy bridge, not a
second target.** Deploying Authentik and its application operator did not migrate
every consumer. Do not interpret a provider record, a Ready Pod or an anonymous
HTTP check as a completed human login.

| Surface                                                         | Current integration                                                                    | Intended boundary                                                                                                   |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Grafana                                                         | Native Generic OAuth uses Authentik; human sign-in validation remains pending          | Preserve existing user IDs, local roles, dashboard ownership and administrator recovery                             |
| VictoriaMetrics                                                 | Authentik proxy launches `/vmui/` on the existing metrics hostname                     | Retain the `prometheus` slug, provider, and access; VMAuth's root is not a dashboard                                |
| Bifrost dashboard                                               | Authentik full proxy plus native administrator login                                   | Private human access; two login layers remain                                                                       |
| Kritika dashboard                                               | Verified native Authentik OIDC on a private native-auth route                          | Reuse the existing browser session; preserve local recovery and deny-default owner/Admin mapping                    |
| Omada controller                                                | Authentik SAML                                                                         | Controller browser login, not Wi-Fi/RADIUS or OpenAPI machine authentication                                        |
| Proxmox pve01 and pve02                                         | Public login-flow checks still return `https://auth.homeops.ca/api/oidc/authorization` | Migrate the actual OIDC clients before retiring Authelia; preserve realm-bound users, grants and recovery access    |
| FreeRADIUS                                                      | The deployed configuration binds `lldap.auth.svc.cluster.local:3890`                   | Decide required network methods before retaining an adapter; migrate its directory dependency before retiring LLDAP |
| PrintStash                                                      | Native Authentik OIDC with an app-specific role scope                                  | Preserve local recovery and original browser-device ownership; verify real human login and library access           |
| Autobrr                                                         | Native Authentik OIDC with one immutable allowed subject                               | Additive login option; original password login remains enabled and automatic redirect remains off                   |
| Hubble, netboot.xyz, Prometheus, Alertmanager, VictoriaLogs UIs | App-owned Authentik proxies via the shared component                                   | Private browser entry points; preserve cluster Service clients, metrics, boot and syslog transport                  |
| Remaining legacy consumers                                      | Authelia/LLDAP where their actual application configuration still uses them            | Inventory and migrate one consumer at a time; do not remove the old issuer first                                    |
| MCP servers and automated workers                               | Scoped transport/backend credentials and backend RBAC                                  | Authentik can protect appropriate entry points, but web SSO does not replace machine authorization                  |
| Kubernetes, Talos and SSH                                       | Native API/client certificates or existing SSH identities                              | Preserve scoped machine credentials and protected recovery access                                                   |

Grafana's November 8 `Login failed / User sync failed` was reproduced alongside
`attempt to write a readonly database` and an `emergency_ro` RBD mount. That is
a data-volume failure; changing OAuth providers cannot repair it. Restore actual
database writeability before performing the separate OIDC migration and human
login/identity tests. A Ceph `HEALTH_OK` result does not establish that an existing
client mapping is writable.

The remaining rollout order is: validate real Grafana login, identity and recovery
on its configured Authentik integration, then migrate the remaining verified
consumers with identity-preserving rollback. The historical RBD incident is not
proof of a current read-only mount or permission to reinitialize a database.
Only after the last real consumer is moved and the observation period passes can
Authelia be disabled. LLDAP retirement has its own LDAP/RADIUS consumer gate.
No blanket identity cutover, password/passkey migration, administrator grant or
legacy-database deletion is implied by this strategy.

The read-only December 13 check found no LDAP sources inside Authentik: it is not
using LLDAP as its upstream directory. The default MFA-validation stage still
skips unenrolled users and has a zero last-validation threshold. Those are current
configuration facts, not an approved enforcement/session policy. Agree enrollment,
recovery and sensible session reuse/administrative step-up before changing them;
a trusted LAN is not by itself a reason to bypass authentication.

Autobrr's app-owned OIDC provider and app-scoped Vault/ESO credentials are
provisioned before enabling the native client. Its access policy names the
existing owner, and `AUTOBRR__OIDC_ALLOWED_SUBJECT` requires that principal's
immutable hashed subject rather than relying on an email match. The issuer uses
`HashedUserID`, matching Authentik's native `User.uid`. The native login creates
an application session rather than rewriting the original password account.
The original local login stays enabled and automatic redirect stays off.
These application/provider objects are not owned by a native blueprint.

Validate provider discovery and the native OIDC configuration response, strict
callback matching, PKCE/state, denied-principal policy and the preserved local
login form. A real existing-owner browser login/logout is a separate acceptance
check; do not issue an impersonated user token to manufacture it. Roll back by
removing the added OIDC environment fields and identity dependency, not resetting
the user database or regenerating the retained app credential.

PrintStash's OIDC identities are issuer/subject-bound and additive; the native
implementation does not link an existing local account by email. Its original
local administrator, user ID, library ownership and paired-browser credentials
remain intact. The app-specific native blueprint maps the current owner and
existing administrator group to `printstash-admins` only in this application's
token; it does not add either identity to directory groups. Native collection
and printer grants remain PrintStash-owned. Keep capture/API authentication
independent from browser SSO and retain the local recovery path.

The infrastructure UI proxies share
[one component](../kubernetes/components/authentik-proxy/README.md), but not a
blanket gateway policy. Their providers are provisioned before route changes.
The core Cilium/monitoring/logging Kustomizations must not depend on Authentik:
that would put an optional browser UI into the cluster's bootstrap dependency
chain. Their backend NetworkPolicies preserve trusted cluster Service clients
and independent boot/syslog ports while keeping direct LAN UI traffic behind
the private front door. Browser SSO does not replace machine authorization.

### What is still missing, and what standardization means

The deployed default Authentik login flow has an MFA-validation stage, but its
`not_configured_action` is `skip`. It therefore does not require an unenrolled
user to enroll. Existing passkey enrollment is not estate-wide MFA enforcement.
Enrollment and tested recovery must precede changing that policy; a technical
OIDC canary is not a substitute for the real user's login/recovery test.

Authentik is the common identity authority, not a universal appliance API.
These are integration targets, not claims that each cutover is complete:

| Surface              | Integration boundary                                                                                                                     |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Proxmox              | Authentik OIDC for supported browser login; separately scoped native API tokens and PVE authorization for automation                     |
| OPNsense             | Supported LDAP/RADIUS login and group/privilege mapping; native scoped API credentials remain separate                                   |
| TrueNAS              | Verify supported directory integration separately from API access; CE does not support AD/LDAP-user-linked API keys                      |
| Omada                | SAML for controller browser login; OpenAPI machine authentication is separate; APs normally send WPA-Enterprise RADIUS                   |
| Brocade and MikroTik | Verified firmware-specific management RADIUS/role mapping; wired 802.1X and accounting are separate configurations                       |
| SSH hosts            | Managed keys or short-lived OpenSSH certificates where supported, with explicit account/sudo authorization and protected recovery access |
| Kubernetes and Talos | Supported API authentication plus scoped authorization; Talos client certificates are not replaced by browser SSO                        |

An interactive assistant currently uses the credentials authorized for its MCP
connections. The application operator's reconciliation principal is not its
estate-wide identity. Some entry points, such as Radar, already use Authentik
and app-scoped authorization; that does not commission one cross-platform agent
identity or lifecycle.

The target is attributable, least-privilege automation identities, with separate
per-backend credentials where a platform cannot consume central tokens. Do not
reuse one administrator key everywhere or create local full-admin accounts to
make the diagram look complete. Lifecycle must cover group changes, application
sessions, API tokens, SSH keys/certificates and network credentials; disabling an
IdP user alone does not revoke every issued backend credential.

Authentik is the default standard, not one member of a permanent evaluation
stack. Before retaining an additional RADIUS adapter, identify the required client
capability that Authentik cannot supply and ask the owner to choose between that
adapter, an applicable Enterprise feature, or deferring the capability. Existing
manifests are not evidence that every enabled protocol is a requirement.

The [native RADIUS provider](https://docs.goauthentik.io/add-secure-apps/providers/radius/)
currently supports PAP password authentication in Community Edition.
Certificate-based EAP-TLS requires Enterprise; CHAP, MS-CHAP/MS-CHAPv2 and
accounting are not supported. The RADIUS outpost supports TOTP/static-code MFA,
but not WebAuthn/passkeys. Browser passkey support does not change that protocol
boundary. No Enterprise purchase or extra adapter is selected by this document.

The current LLDAP backend and controller-only NAS client entries are not a
commissioned fleet-wide Wi-Fi deployment. If certificate-based network access is
chosen, verify actual AP/switch source addresses, certificate trust and any
required VLAN/accounting behavior. Do not assume PEAP/MSCHAPv2 can validate
Authentik password hashes through LDAP. Keep existing SSIDs, production port
authentication and recovery logins unchanged until the chosen path is tested.
Authelia and LLDAP retire after their actual consumers migrate, not by adding
another parallel identity source.

## Current decision and rollout (2026-10-26)

Use **Authentik Community Edition as the target identity authority**, managed by
Flux, the existing Helm/External Secrets operators, **authentik-operator for its
supported OAuth2/proxy applications**, and native
[blueprints](https://docs.goauthentik.io/customize/blueprints/) for the remaining
identity/protocol objects. Sean approved this hybrid target on 2026-10-26.
The application operator does not replace user/group lifecycle management.

Sean authorized staged rollout on 2026-10-27 after the NAS exporter repair.
[Tracker #4738](https://github.com/osnabrugge/home-ops/issues/4738) holds the
remaining consumer cutovers and retirement gates. Operator deployment is not
permission to remove Authelia or retire recovery access; broad changes still
require separate observed rollouts.

The existing deployment is Authentik 2026.8.5. The GitOps foundation mounts:

- [Identity groups](../kubernetes/apps/auth/authentik/blueprints/groups.yaml):
  adopt the two existing non-superuser group definitions. Memberships, roles
  and the built-in administrator group are deliberately unchanged.
- [LDAP configuration](../kubernetes/apps/auth/authentik/blueprints/ldap.yaml):
  adopt the existing LDAP application/provider without changing its flows,
  certificate, users or outpost connections.
- [Omada SAML configuration](../kubernetes/apps/network/omada-controller/identity/blueprint.yaml):
  the application owns its declaration; its ConfigMap lives in namespace `auth`
  so Authentik can mount it. Its Kustomization has no Authentik dependency;
  Authentik depends on the ConfigMap owner to avoid a bootstrap cycle.
- [Application-operator identity](../kubernetes/apps/auth/authentik/blueprints/operator.yaml):
  declares a dedicated non-human service principal and its reconciliation role.
  Its token is stored in Key Vault and delivered through External Secrets, not
  issued to an interactive agent or added to a human administrator group.

This is an adoption of existing configuration, **not an estate-wide SSO cutover**.
Authelia still uses LLDAP and retains the existing Proxmox/Grafana/NetBox OIDC
registrations. An Authentik provider record does not prove that its consumer is
configured or that login works. Omada's existing connection now uses the current
`omada` IdP metadata URL instead of the obsolete `omada-saml` URL, after verifying
an identical signing-certificate fingerprint. Its end-to-end user login still
requires verification. Existing human identities and grants are unchanged;
only the dedicated controller service principal is added.

The app-owned SAML blueprint preserves the existing mappings and adds the
vendor-required `username` and `usergroup_name` claims. The group claim emits
existing memberships only. The audience matches Omada's published Entity ID
(`:8043/...`); that identifier is not the reachable ACS, which stays on Envoy
HTTPS/443. RelayState remains the documented Base64 of `resourceId_omadaId`.
See [TP-Link's SAML configuration and -1001 troubleshooting guide](https://www.omadanetworks.com/us/document/26917/).

### Omada SAML is controller login, not network access

The [Omada integration guide](https://integrations.goauthentik.io/networking/omada-controller/)
configures SAML browser sign-in to the controller. It does not configure
WPA-Enterprise Wi-Fi, wired 802.1X, RADIUS accounting or the controller's OpenAPI
machine credentials.

The native blueprint adopted the existing `omada` application and
`Provider for Omada SAML`; it did not create an alternate login integration.
The controller's SAML settings and Authentik's provider are the two necessary
ends of that same trust, not redundant configuration. Do not remove either
side or create another provider by following the guide again. Change managed
SAML attributes in the app-owned blueprint so reconciliation does not undo a
manual UI edit. A newer guide's entitlement mapping is a separate access-model
change, not permission to rewrite existing memberships or administrator grants.

### Operator and native-blueprint ownership

[SlashNephy/authentik-operator](https://github.com/SlashNephy/authentik-operator/blob/main/docs/spec.md)
currently excludes creating users/groups/policies and the SAML, LDAP, SCIM and
RADIUS providers. It is useful for its supported OAuth2/proxy application scope,
but cannot manage this complete identity design alone.
[The deployed operator](../kubernetes/apps/auth/authentik-operator/app/helmrelease.yaml)
is pinned to 2026.11.0, matching the Authentik 2026.11 minor. Its dedicated
reconciliation credential is a non-superuser with no group memberships; do not
replace it with a bootstrap or interactive-agent credential.

CI checks the inline OCI chart's exact `spec.chart.spec.ref.tag` against both
native helper CronJob images. Run `mise exec yq -- python3 scripts/check_authentik_images.py`
after changing that pin; changing the chart delivery format must not disable the
image-compatibility check.

The operator's [editor schema](../kubernetes/apps/auth/authentik-operator/schemas/authentikapplication_v1alpha1.json)
is derived from the installed `authentikapplications.authentik.starry.blue`
CRD's `v1alpha1` OpenAPI schema. Refresh it when updating that API; consumer
manifests reference this app-owned copy because the shared schema catalog does
not publish this custom resource. Credentials come from Azure Key Vault through
External Secrets, not encrypted manifests in Git.

The pinned native role importer cannot select third-party
`guardian.view_roleobjectpermission`, and its codename-only lookup would also
grant Django's unrelated `auth.view_group` alongside
`authentik_core.view_group`. Bootstrap those two exact required permissions via
the supported role-permission API, remove the unrelated `auth.view_group`, and
verify the resulting permission set. The blueprint deliberately omits those two
API-managed grants. Recovery of a deleted role must repeat this verified step;
do not compensate by granting superuser.

| Reconciler                 | Ownership                                                                                    |
| -------------------------- | -------------------------------------------------------------------------------------------- |
| authentik-operator         | Supported OAuth2/proxy applications, providers and policy bindings; CRs beside each consumer |
| Native blueprints          | Users/groups/policies/flows and SAML/LDAP/SCIM/RADIUS objects outside the operator's scope   |
| Flux/Helm/External Secrets | Kubernetes deployment, pinned versions and approved secret references                        |

Never let two reconcilers own the same application, provider or binding. The
deployed native reconciliation job applies groups, LDAP, the controller service
identity and Omada SAML; it does not own the Grafana OAuth provider. Inventory live ownership before
adoption, use `Retain` plus reviewed `IfMatch`, and stop on mismatches rather than
using `Force` to make the migration succeed. Test the operator first with a new
non-production application and both allowed and denied principals.

Kritika uses the `kritika-native` confidential OAuth2 client, owned beside the
consumer. Its private route reaches the headless native backend directly.
The original `kritika` proxy objects remain declared for rollback, not as an
active second authentication hop: proxy-session renewal redirected API fetches
to the issuer and conflicted with the native dashboard's strict CSP.
Private account/administration APIs require native sessions and same-origin
mutation checks; identity headers cannot replace that authentication.
The native portal entry launches `/auth/login/oidc`, with one strict
`/auth/callback/oidc` redirect. Standard signed profile username/group claims
match the existing app-specific owner/administrator access, with no new global
memberships and `defaultRole: none`. Its identities bind to issuer/subject,
not email. The managed credential is shared only between the two consumers.
Actual browser sign-in reused the Authentik session and produced a native
administrator session without another password; forged callback state was denied.
The original proxy identities and local recovery password remain, rather than
being converted, re-adopted or given a second reconciler. The signed public
webhook route remains separate from the private UI and authentication paths.

LiteLLM administration uses a separate app-owned full-proxy application at
`litellm-admin.homeops.ca`, restricted to the existing owner/administrator
binding. The LAN route goes through Authentik, never directly to LiteLLM's
management API. Its native administrator login remains required; this is not
Enterprise OIDC, identity auto-linking or a new application-role grant. The
admin identity/route depend on the gateway, not the reverse, so failed identity
reconciliation does not stop the keyed inference/MCP endpoint. The headless
proxy backend avoids the known same-node ClusterIP return-path fault, while
backend ingress permits only the existing Authentik server selector in addition
to the gateway's existing approved clients.

The [private loopback OIDC canary](../kubernetes/apps/auth/authentik-operator/canary/application.yaml)
passed normal technical-user authentication and consent, PKCE authorization-code
exchange, ID-token signature/audience/issuer/nonce validation and userinfo matching.
Native policy evaluation rejects the operator service principal. A controlled
canary-name edit was automatically repaired on resync without changing application
identity or credential UID/hash. These are canary tests, not proof of a real
human consumer cutover. The canary is hidden from the normal app dashboard and
does not grant access to existing applications.

Unpackerr v1 is now a new operator-managed proxy application. Its app-owned
[declaration](../kubernetes/apps/default/unpackerr/identity/application.yaml)
allows the existing administrator group, while Unpackerr itself grants only
five read permissions for insights. Direct backend ingress is restricted to the
proxy and Prometheus; the metrics key has no UI API access. This new integration
does not migrate the existing Grafana/Proxmox/NetBox identities or prove a human
SSO login.

Blueprints apply declared attributes by stable name/slug. In the pinned version,
discovery compares file hashes; an unchanged file is not sufficient proof of
repairing a manual UI edit. The
[blueprint reconciliation CronJob](../kubernetes/apps/auth/authentik/app/blueprint-reconcile.yaml)
therefore runs the native importer every 15 minutes, with overlapping runs
forbidden and explicit failure on invalid or unapplied content. It uses the
existing database credentials, not a new administrator API token. Its image must
stay aligned with the Helm chart's Authentik version.

`state: present` re-enforces specified fields; omitted fields, including existing
credentials and memberships, remain outside this adoption. A removed file does
**not** prune the created objects; use a reviewed explicit `state: absent` for
retirement. This configuration is not a replacement for a verified Authentik
database backup.

### Protocol and licensing boundaries

| Need                                               | Authentik CE fit and limit                                                                                                                              |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Central directory, OIDC/OAuth2, SAML, LDAP outpost | Available; consumer federation and authorization still need initial configuration                                                                       |
| Web passkeys                                       | Available; enroll/test recovery before making an existing human login flow passkey-only                                                                 |
| SCIM provisioning                                  | Static-token SCIM is available; SCIM OAuth authentication is Enterprise                                                                                 |
| RADIUS                                             | PAP is available; EAP-TLS is Enterprise. Use the existing FreeRADIUS capability if free EAP-TLS is required, rather than promising one-product coverage |
| PIM/governance and delegated agent accounts        | Do not promise the Enterprise access-request/lifecycle/agent-account features in CE                                                                     |

WebAuthn/passkeys do not authenticate LDAP simple binds or RADIUS PAP. Use scoped
machine credentials or a separately designed certificate-based network flow.
A normal CE service account is distinct from the paid delegated agent-account
feature. See [Enterprise boundaries](https://docs.goauthentik.io/enterprise/enterprise-features/).

### Wi-Fi RADIUS and controller migration

The LAN RADIUS endpoint `192.168.69.132` is FreeRADIUS, with UDP 1812 for
authentication and UDP 1813 for accounting. Its current directory backend is
LLDAP, not the Authentik LDAP provider.

For normal WPA-Enterprise, the AP is the RADIUS client; the controller
distributes configuration. Keep a LAN-reachable endpoint in the WLAN profile,
not a `*.svc.cluster.local` address. Cluster DNS is appropriate for the
FreeRADIUS-to-directory connection. The current controller's RADIUS proxy is
disabled. If enabling a proxy later, authorize its actual packet source;
a controller's LoadBalancer address is not automatically its outbound address.
Controller-hosted captive-portal authentication is a different traffic flow.

Keep SkyBridge's existing security, password, VLAN and PMF settings unchanged
during AP adoption. Pilot the new authentication on a separately named SSID.
An existing AP still managed by oc01 can broadcast that pilot before controller
migration; alternatively, use one spare or low-impact AP on the new controller.
Backend EAP tests can run before either over-the-air test.

A healthy pod and listening UDP ports do not establish working Wi-Fi access.
Verify the AP source-IP allowlist, shared secret, selected EAP method, directory
authorization, server-certificate validation and actual client reconnection.
A PAP `radtest` is not an EAP test. Do not assume PEAP/MSCHAPv2 can validate
against a generic LDAP bind or Authentik's password hashes. Accounting must
also be configured and tested separately; publishing port 1813 is insufficient.
The existing controller-only client entries and image-default EAP configuration
are not a completed Authentik-backed Wi-Fi deployment.

### Readiness checkpoint before collaborator access

The 2026-12-10 read-only check found all 16 operator-managed applications Ready
and all enabled native blueprints successful. Discovery, PKCE S256 and RSA
signing-key retrieval passed for Grafana, the private canary, Kritika native,
Autobrr, PrintStash and PDM. LiteLLM administration is a proxy consumer, not a
native OIDC consumer to validate by that same test.

The native policy engine rejected the existing nonmember, non-superuser operator
service principal for every policy-bound application. This is a technical
negative test, not a human login or proof of a future user's effective grants.
The legacy `ldap` and `omada` applications have no application-policy bindings;
the same principal passed their application-level policy check. Backend
permissions still apply, but these are not deny-default application boundaries.
Review existing bind users and controller role mapping before restricting those
applications; do not break their current consumers by guessing a group.

FreeRADIUS's live configuration validation and a signed localhost Access-Reject
for a nonce nonexistent identity passed. Its readiness probe now performs that
protocol check instead of assuming a running process is ready. The shared
secret travels on a private file descriptor, not in command arguments or a
written credential file. Liveness remains process-based to avoid restart loops
during dependency trouble. A negative probe does not establish a successful
directory login, EAP method, over-the-air access, role mapping or accounting.

Do not activate new service identities yet: the default MFA stage still skips
unenrolled users, and the unbound legacy applications need explicit authorization
review. Preserve existing identities, local recovery and network-device settings.
Enrollment/recovery and selected service access must pass positive and negative
human acceptance checks before enabling collaborator accounts.

### Isolated security-testing lab: proposed access boundary

This is a commissioning design, not a deployed sandbox, account grant or
authorization to scan any environment.

- Use separate disposable VMs for each collaborator and separate target VMs.
  Keep the lab off the production Kubernetes cluster and its storage/network
  trust. A namespace, ordinary container or the pending gVisor RuntimeClass is
  not the security boundary for potentially hostile test code.
- Prefer a dedicated lab host. If an existing Proxmox host is selected, first
  approve capacity, exact VM/storage IDs, an isolated bridge/VLAN and rollback.
  Sharing a hypervisor remains a residual risk; do not present it as equivalent
  to dedicated hardware. No host configuration or VM creation is approved by
  this document.
  The read-only capacity check reported four CPU cores and about 15.5GB RAM on
  `pve02`, with about 103GB free in its local ZFS pool at that instant. That is a
  small-lab candidate, not an unrestricted local-LLM or multi-tenant load budget;
  capacity and existing guest obligations must be checked again before allocation.
- Put VPN/bastion access on the trusted side. Deny lab-originated access to
  production, management, storage, household/IoT networks and cloud metadata by
  default for both IPv4 and IPv6. Do not provide production VLAN trunks, shared
  host mounts, cluster credentials, appliance keys or production-capable MCP
  connections to a guest. Outbound access needs an explicit target/package
  allowlist, not unrestricted Internet scanning.
- Keep lab-only principals in a separate lab identity boundary. A trusted
  Authentik-protected entry broker can authorize access without passing its
  production credentials into a guest. Compromise of the test directory or a
  lab guest must not grant access to the production IdP.
- A separate services identity can use production Authentik, with MFA and
  recovery enrollment, but stays inactive with no groups, applications, RADIUS,
  VPN, SSH, appliance or administrator grants until an explicit per-service
  allowlist exists. Do not infer access from friendship or a shared email, or
  link the two identities by email.
- Give each person separate credentials and sessions; do not share accounts.
  Administrative access inside an approved disposable VM does not imply
  hypervisor, network-device or production access. Keep names, email addresses,
  enrollment secrets and passwords out of public plaintext manifests.
- Before enabling access, verify denied routes to production, cross-guest
  isolation, allowed entry/target paths, resource limits, log retention,
  snapshot/reset and revocation. Test disabling both identities and their
  issued sessions/keys, not just hiding a portal tile.
- Before each authorized exercise, record the owners' explicit target scope,
  permitted methods, time window, stop contact and cleanup/retention rules.
  Use synthetic data and separate lab-only agent/tool credentials. Account
  access is not permission to test unrelated or production targets.

### Next controlled migration stages

1. Keep the verified operator/canary and inventory actual consumers, recovery,
   backups and required issuer/reachability before moving existing logins.
   Do not repoint Authelia's issuer first.
2. Manage human/service identity declarations and memberships through reviewed
   encrypted blueprints/approved secret storage, not public plaintext Git.
   Passwords, passkey enrollment, MFA recovery material and private keys remain
   outside general MCP memory and public manifests. Existing passwords/passkeys
   do not automatically migrate; do not link identities solely by matching email.
3. Sean selects the future automation identity and authorized groups. Do not use
   bootstrap credentials to self-grant estate-wide access.
4. Migrate one consumer at a time, starting with the confirmed Grafana OIDC
   consumer. Preserve existing user IDs, ownership and roles; prove real human
   login, denied-user handling, logout and break-glass recovery before disabling
   its old integration. Verify the actual Proxmox realm and NetBox LDAP backend;
   an Authelia client registration is not proof of consumer use.
   Grafana's consumer now uses its adopted Authentik application/provider.
   Private, immutable subject continuity preserves the existing Generic OAuth
   binding; roles remain Grafana-managed and email lookup is disabled. Local
   administrator recovery and legacy Authelia credentials remain available for
   rollback. Normal human Authentik MFA/login, the unchanged user/role and logout
   still need owner validation; the technical canary is not that evidence.
5. Inventory forward-auth/API/callback/WebSocket paths and migrate them without
   breaking machine clients. Test passkey enrollment/recovery before enforcing
   passwordless human login. Validate both LAN and real external access when
   gateway/DNS exposure changes.
6. When the last actual Authelia consumer is migrated, disable it reversibly and
   observe for at least seven days before a separate workload/route removal.
   Retain its database, credentials and verified backup for rollback; this plan
   does not authorize deleting a database or PVC.
7. Retire LLDAP only after its own remaining consumers, including any NetBox and
   FreeRADIUS binds, are migrated and verified. Authelia retirement does not
   establish that the directory is unused.

Central group changes can govern all _integrated_ consumers, but the first
OIDC/SAML/LDAP/RADIUS trust and role mapping is still per service. Kubernetes and
Talos API access also require their own supported authorization and credentials;
web SSO does not replace Talos client certificates. Preserve minimal protected
break-glass access for an IdP outage rather than provisioning ad-hoc agent admins.

## Historical proposal (not the current deployed-state reference)

The sections below preserve the earlier LLDAP/Authelia/FreeRADIUS proposal and
examples. They are not evidence of completed integrations or current protocol
support. In particular, their claims that Authentik has no RADIUS and that Talos
can be configured as a normal SSSD host are not applicable. Use the current
decision above and verify live consumers before following a legacy example.

### Legacy overview

This document describes the centralized identity and authentication stack for
the homeops.ca infrastructure. It replaces per-device local accounts with a
single source of truth (LLDAP) fronted by a modern SSO/MFA layer (Authelia)
and a RADIUS backend (FreeRADIUS) for network-level authentication.

---

## Solution Comparison

Multiple solutions were evaluated before settling on the LLDAP + Authelia +
FreeRADIUS stack. The tables and notes below capture the full comparison so
the trade-offs are clear and the stack can be revisited if requirements change.

### Identity Directory (user store)

| Solution      | Type                | LDAP               | OIDC IdP              | RADIUS                | Resource use                   | Complexity | Notes                                                                                                                   |
| ------------- | ------------------- | ------------------ | --------------------- | --------------------- | ------------------------------ | ---------- | ----------------------------------------------------------------------------------------------------------------------- |
| **LLDAP** ✅  | Lightweight LDAP    | ✅ native          | ❌ (needs Authelia)   | ❌ (needs FreeRADIUS) | Very low (~30 MB)              | Low        | Purpose-built for homelabs; clean web UI; SQLite; no Kerberos overhead                                                  |
| **FreeIPA**   | Full enterprise IdM | ✅ native          | ✅ (Keycloak bundled) | ✅ (via FreeRADIUS)   | Very high (needs dedicated VM) | Very high  | Red Hat's full stack: Kerberos, DNS, CA, sudo policies — massive overkill; requires its own DNS zone and Kerberos realm |
| **Authentik** | Modern IdP          | ✅ LDAP outpost    | ✅ native OIDC + SAML | ❌                    | Medium (~300 MB)               | Medium     | All-in-one IdP with polished UI; replaces both LLDAP + Authelia; no built-in RADIUS; see note below                     |
| **Keycloak**  | Enterprise IdP      | ✅ LDAP federation | ✅ native OIDC + SAML | ❌                    | High (JVM, ~512 MB+)           | High       | Industry-standard; excellent Entra ID federation; heavy JVM footprint — overkill for single-tenant homelab              |
| **Kanidm**    | Modern Rust IdP     | ✅ native          | ✅ native OIDC        | ❌ (planned)          | Low (~100 MB)                  | Medium     | Rust-based, opinionated security-first design; RADIUS not yet production-ready; promising for the future                |

### MFA / SSO Layer

| Solution        | Forward-Auth     | OIDC IdP  | TOTP | WebAuthn | Duo Push    | Notes                                                             |
| --------------- | ---------------- | --------- | ---- | -------- | ----------- | ----------------------------------------------------------------- |
| **Authelia** ✅ | ✅ native        | ✅ native | ✅   | ✅       | ✅          | Lightweight Go binary; pairs perfectly with any LDAP backend      |
| **Authentik**   | ✅ native        | ✅ native | ✅   | ✅       | ✅          | Can replace both LLDAP + Authelia; heavier but fewer moving parts |
| **Keycloak**    | ✅ (via adapter) | ✅ native | ✅   | ✅       | ✅ (plugin) | Complex realm/client model                                        |
| **Kanidm**      | ❌ (not yet)     | ✅ native | ✅   | ✅       | ❌          | No forward-auth yet — cannot protect arbitrary web apps today     |

### RADIUS Backend

| Solution            | LDAP backend          | EAP/802.1X                | VLAN assignment   | Web UI           | Notes                                                                                                                                   |
| ------------------- | --------------------- | ------------------------- | ----------------- | ---------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| **FreeRADIUS** ✅   | ✅ native             | ✅ full EAP-TLS/TTLS/PEAP | ✅ via attributes | ❌ config files  | Industry standard; excellent LDAP module; highly flexible                                                                               |
| **OpenWISP RADIUS** | ✅ (wraps FreeRADIUS) | ✅                        | ✅                | ✅ Django web UI | Self-service guest registration, SMS/email verification, accounting — best fit if replacing Omada vouchers; see dedicated section below |
| **Radsecproxy**     | ❌ (proxy only)       | ✅ (proxy)                | ❌                | ❌               | RADIUS-to-RadSec forwarding proxy only; not an auth server                                                                              |

---

### OpenWISP / openwisp-radius — Detailed Analysis

[OpenWISP](https://openwisp.org/) is an open-source WiFi network management
platform originally built for community / public WiFi deployments.
[openwisp-radius](https://openwisp-radius.readthedocs.io/) is its RADIUS
management module that wraps FreeRADIUS with a Django web UI and REST API.

**What it provides:**

| Feature                                | Detail                                                                                                                  |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| **Web UI**                             | Django-based admin: RADIUS users, groups, NAS clients, accounting records                                               |
| **Captive portal / self-registration** | Built-in guest registration page with email/SMS/social-login verification — directly replaces Omada vouchers            |
| **Voucher system**                     | Generate time-limited access tokens identical in concept to Omada's captive portal but unified with the identity system |
| **FreeRADIUS integration**             | openwisp-radius generates `freeradius.conf` and syncs users to FreeRADIUS automatically                                 |
| **REST API**                           | Full REST API for programmatic account management                                                                       |
| **Accounting**                         | Per-user session time, data usage, online-time limits                                                                   |
| **Social login**                       | OAuth2/OIDC social login for guest self-registration                                                                    |
| **VLAN assignment**                    | Supported via RADIUS attributes                                                                                         |

**Why it was not chosen as the primary stack:**

1. **Identity scope** — openwisp-radius manages RADIUS users only; it does not
   provide LDAP, OIDC, or SSH key management. Non-RADIUS services (Proxmox,
   Grafana, Linux SSH logins) would still need LLDAP/Authelia, duplicating the
   user store.

2. **Complexity** — Requires PostgreSQL, Redis, Celery workers, and a Django
   web server in addition to FreeRADIUS. More runtime overhead than
   LLDAP + Authelia + FreeRADIUS combined.

3. **Scope creep** — Full OpenWISP also bundles network topology management,
   device firmware upgrades, and a network controller — overlapping with Omada,
   NetBox, and Gatus already in the stack.

**Recommendation for guest WiFi specifically:** If retiring the Omada voucher
portal in favour of a branded, self-service guest registration page with
SMS/email verification and per-user accounting is the goal,
openwisp-radius is the best fit. It can co-exist with the LLDAP + Authelia
stack (openwisp-radius handles guest RADIUS accounts; LLDAP handles all
staff/admin accounts). The FreeRADIUS instance in this PR can be replaced
with openwisp-radius's managed FreeRADIUS, or openwisp-radius can be pointed
at the same FreeRADIUS server as a second NAS client.

---

### Why LLDAP + Authelia + FreeRADIUS was chosen

| Requirement                                      | Met by                                            |
| ------------------------------------------------ | ------------------------------------------------- |
| Single user store for all platforms              | LLDAP                                             |
| SSH key management                               | LLDAP `sshPublicKey` + SSSD                       |
| OIDC/SSO for web apps (Proxmox, Grafana, NetBox) | Authelia                                          |
| TOTP + WebAuthn MFA                              | Authelia                                          |
| Forward-auth for arbitrary web apps              | Authelia                                          |
| RADIUS for OPNsense admin auth                   | FreeRADIUS → LLDAP                                |
| 802.1X WPA-Enterprise WiFi (Omada)               | FreeRADIUS → LLDAP                                |
| VLAN assignment via RADIUS                       | FreeRADIUS attributes                             |
| Cluster-native / GitOps                          | All three deploy as Kubernetes workloads via Flux |
| Low resource footprint                           | ~200 MB total across all three                    |
| No cloud dependency for auth                     | Fully self-hosted                                 |

**Authentik as a single-app alternative:** Authentik could replace both LLDAP
and Authelia (built-in LDAP outpost + full OIDC IdP), reducing from three
services to two (Authentik + FreeRADIUS). The trade-off is higher memory
(~300 MB vs. ~30 MB for LLDAP) and more complex configuration. If managing
two separate services (LLDAP + Authelia) becomes a maintenance burden, Authentik
is the recommended migration target.

**Kanidm as a future option:** Once Kanidm's RADIUS support reaches production
quality it could replace all three services with a single Rust binary.
Worth re-evaluating in 12–18 months.

---

## Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                          Cluster (auth namespace)                    │
│                                                                      │
│  ┌──────────────┐    LDAP/3890    ┌────────────────────────────────┐ │
│  │    LLDAP     │◄───────────────►│  Authelia (SSO/OIDC/MFA)      │ │
│  │  User Dir    │                 │  auth.homeops.ca               │ │
│  │ lldap.homeops│                 │  - TOTP / WebAuthn / Passkeys  │ │
│  └──────┬───────┘                 │  - OIDC provider for apps      │ │
│         │ LDAP/3890               │  - Forward-auth middleware      │ │
│         │                         └────────────────┬───────────────┘ │
│  ┌──────▼───────┐                                  │ OIDC            │
│  │ FreeRADIUS   │                                  │                 │
│  │ 192.168.69.124│                                 ▼                 │
│  │  :1812/:1813  │            Proxmox / Grafana / NetBox / other     │
│  └──────────────┘                                                    │
└──────────────────────────────────────────────────────────────────────┘
        │                         │
        │ RADIUS                  │ LDAP (read-only)
        ▼                         ▼
  OPNsense fw01           Linux / Synology DSM
  Omada WiFi AP
```

---

## Components

### 1. LLDAP — Lightweight LDAP Directory

| Property      | Value                                    |
| ------------- | ---------------------------------------- |
| **URL**       | https://lldap.homeops.ca                 |
| **LDAP**      | ldap://lldap.auth.svc.cluster.local:3890 |
| **Base DN**   | `dc=homeops,dc=ca`                       |
| **Admin DN**  | `uid=admin,ou=people,dc=homeops,dc=ca`   |
| **Namespace** | `auth`                                   |

LLDAP is a small, purpose-built LDAP server with a friendly web UI. It stores
users and groups in a SQLite database (backed by Ceph block storage via
VolSync). Services authenticate against it over plain LDAP inside the cluster
(network-isolated; TLS not required on the cluster-internal path but can be
enabled).

**Required service accounts (create in LLDAP web UI after first deploy):**

| Account                    | Purpose                                                       |
| -------------------------- | ------------------------------------------------------------- |
| `uid=authelia,ou=people`   | Authelia LDAP bind (read-only, group `lldap_strict_readonly`) |
| `uid=freeradius,ou=people` | FreeRADIUS LDAP bind (read-only)                              |

**Required groups:**

| Group                   | Members                  | Purpose                     |
| ----------------------- | ------------------------ | --------------------------- |
| `admins`                | All administrators       | Full 2FA policy in Authelia |
| `users`                 | Regular users            | 1FA policy in Authelia      |
| `radius-users`          | WiFi/VPN users           | Permitted RADIUS access     |
| `lldap_admin`           | Admin accounts           | LLDAP management            |
| `lldap_strict_readonly` | `authelia`, `freeradius` | Service-account read access |

---

### 2. Authelia — SSO / MFA / OIDC Provider

| Property               | Value                                           |
| ---------------------- | ----------------------------------------------- |
| **URL**                | https://auth.homeops.ca                         |
| **Namespace**          | `auth`                                          |
| **Replicas**           | 2 (HA)                                          |
| **Session store**      | Dragonfly (Redis-compatible), DB index 3        |
| **Persistent storage** | PostgreSQL (`authelia` DB in CNPG `postgres16`) |

Authelia provides:

- **Forward-auth** middleware — Envoy Gateway can redirect unauthenticated
  requests to auth.homeops.ca before forwarding to the backend. Configure per
  HTTPRoute using `extensionRef` to an `AuthPolicy`.
- **OIDC** — acts as an OpenID Connect Identity Provider for apps that support
  OAuth2/OIDC (Proxmox, Grafana, NetBox, etc.).
- **MFA** — supports TOTP, WebAuthn/FIDO2 passkeys, and Duo Push.

#### OIDC Client Registration

Pre-registered clients (secrets stored in Azure Key Vault under the `authelia`
secret key):

| Client ID | App         | Policy     | Redirect URI                                     |
| --------- | ----------- | ---------- | ------------------------------------------------ |
| `proxmox` | Proxmox VE  | two_factor | `https://proxmox.homeops.ca`                     |
| `grafana` | Grafana     | one_factor | `https://grafana.homeops.ca/login/generic_oauth` |
| `netbox`  | NetBox IPAM | one_factor | `https://netbox.homeops.ca/oidc/callback/`       |

Add new clients by editing
[the Authelia configuration](../kubernetes/apps/auth/authelia/app/resources/configuration.yaml) and adding the client secret
to the `authelia` AKV secret.

#### Proxmox OIDC Setup

In Proxmox **Datacenter → Realms → Add → OpenID Connect**:

| Field            | Value                                            |
| ---------------- | ------------------------------------------------ |
| Realm            | `authelia`                                       |
| Issuer URL       | `https://auth.homeops.ca`                        |
| Client ID        | `proxmox`                                        |
| Client Key       | `<AUTHELIA_OIDC_CLIENT_PROXMOX_SECRET from AKV>` |
| Username Claim   | `preferred_username`                             |
| Default Groups   | (map via group-sync or set manually)             |
| Autocreate Users | enabled (first login)                            |

#### Grafana OIDC Setup

The current [Grafana instance](../kubernetes/apps/observability/grafana-operator/instance/grafana.yaml)
uses native Authentik Generic OAuth, not the historical Authelia example above.
Its app-owned identity adopts the existing provider rather than creating a
second owner or changing provider identity.

Restore the Vault-backed `grafana` fields
`GRAFANA_AUTHENTIK_CLIENT_ID`, `GRAFANA_OAUTH_CLIENT_SECRET` and
`GRAFANA_OAUTH_LEGACY_SUBJECTS` along with the Authentik identity state.
The last field supplies private immutable subject continuity for existing
Grafana OAuth bindings; never regenerate it or replace it with email-based
account linking. Roles remain local to Grafana, and administrator recovery
and service-account tokens are retained.

Reconcile identity secrets, then identity, then the instance. Machine tests
verify the PKCE/state authorization redirect, callback client authentication
and claims/policies; they do not impersonate a human MFA session. Complete a
normal allowed-user login, verify the existing user and role, and log out
before declaring the human cutover accepted or retiring its rollback path.

#### Synology DSM OIDC Setup

DSM 7.1+ supports OIDC natively under **Control Panel → Domain/LDAP → SSO Client**:

| Field              | Value                                                      |
| ------------------ | ---------------------------------------------------------- |
| Profile            | OpenID Connect                                             |
| Account type       | domain/local                                               |
| Name               | homeops Authelia                                           |
| Well-Known URL     | `https://auth.homeops.ca/.well-known/openid-configuration` |
| Application ID     | (new client — register in the Authelia configuration)      |
| Application Secret | (from AKV)                                                 |

---

### 3. FreeRADIUS — RADIUS for Network Devices

| Property            | Value          |
| ------------------- | -------------- |
| **LoadBalancer IP** | 192.168.69.132 |
| **Auth port**       | 1812/UDP       |
| **Acct port**       | 1813/UDP       |
| **Backend**         | LLDAP via LDAP |
| **Namespace**       | `auth`         |

The [LDAP module](../kubernetes/apps/auth/freeradius/app/resources/ldap.conf)
still binds to LLDAP. ConfigMap file extraction does not migrate that backend,
grant device access or commission an EAP method.

The signed localhost readiness probe checks an expected `Access-Reject`; it
does not prove a real LDAP login, group restriction, accounting, VLAN assignment
or over-the-air WiFi authentication. The current default site does not contain
a `radius-users` authorization condition, so do not claim that group is enforced.

Use the [RADIUS / LLDAP integration guide](RADIUS-LLDAP-SETUP.md) for the actual
client source IPs, vault field mappings and device-specific acceptance gates.
Production device changes require their own approval and tested local recovery.

---

## SSH Key Management

LLDAP stores the `sshPublicKey` attribute per user (OpenLDAP `ldapPublicKey`
schema). Linux hosts can query LLDAP at login to fetch authorized keys using
`sss_ssh_authorizedkeys` (from `sssd`) or a small `AuthorizedKeysCommand`
script.

### SSSD integration (Talos nodes / Linux desktops)

```ini
# /etc/sssd/sssd.conf
[sssd]
services = nss, pam, ssh
domains  = homeops.ca

[domain/homeops.ca]
id_provider     = ldap
auth_provider   = ldap
ldap_uri        = ldap://lldap.auth.svc.cluster.local:3890
ldap_search_base = dc=homeops,dc=ca
ldap_user_search_base  = ou=people,dc=homeops,dc=ca
ldap_group_search_base = ou=groups,dc=homeops,dc=ca
ldap_default_bind_dn   = uid=sssd,ou=people,dc=homeops,dc=ca
ldap_default_authtok   = <service-account-password>
ldap_user_ssh_public_key = sshPublicKey

[ssh]
ssh_authorizedkeys_command = /usr/bin/sss_ssh_authorizedkeys
```

In `/etc/ssh/sshd_config`:

```
AuthorizedKeysCommand    /usr/bin/sss_ssh_authorizedkeys %u
AuthorizedKeysCommandUser nobody
```

---

## Guest WiFi

Two approaches; both can coexist:

### Option A — Omada Voucher Portal (current)

Keep the existing Omada captive portal voucher system for guests. No changes
needed; RADIUS is only used for the secured employee/IoT SSIDs.

### Option B — Authelia Guest Accounts

Create a restricted LLDAP group `guests` and issue time-limited LLDAP accounts.
Authelia enforces `one_factor` for this group and the guest SSID uses
WPA-Enterprise pointing at FreeRADIUS.

**Recommendation:** Keep Option A for casual guests; use Option B for
contractors or temporary workers who need network + service access under their
own identity (audit trail).

---

## Remote Access (WireGuard + MFA)

WireGuard provides the VPN tunnel; Authelia adds MFA enforcement at the
application layer.

```
External User
  └─► WireGuard endpoint (fw01 or dedicated pod)
        └─► Cluster internal network
              └─► Application (protected by Authelia forward-auth)
```

### Option A — WireGuard on OPNsense fw01

- **WireGuard** plugin already supported by OPNsense.
- Each user gets a WireGuard keypair and a static IP in the VPN range.
- After connecting, HTTPS app access still goes through Authelia for MFA.
- **Pros:** Firewall-native; no extra cluster components.
- **Cons:** Keys managed manually on fw01; no LDAP integration for WireGuard
  itself (WireGuard is key-based, not password-based).

### Option B — WireGuard-as-Kubernetes-workload (wg-easy or Netbird)

Deploy a self-hosted WireGuard management UI (e.g., `wg-easy`) as a cluster
app behind Authelia forward-auth. Users log in via Authelia (TOTP/passkey),
then receive their WireGuard config.

- **Pros:** Web-managed keys; OIDC login for self-service.
- **Cons:** Extra cluster component; needs a LoadBalancer IP for the WireGuard
  UDP port.

**Recommendation:** Start with Option A (fw01 WireGuard) since OPNsense support
is built-in and requires no new cluster services. Migrate to Option B if
self-service key management becomes a requirement.

---

## Azure AD / M365 Considerations

Even though Azure AD is explicitly **not** the primary identity provider for
local infrastructure, there are valid integration points:

| Scenario                | Approach                                                                                                                                   |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Azure Key Vault secrets | Already implemented — ExternalSecrets operator pulls from AKV                                                                              |
| M365 SSO for web apps   | Configure Authelia as SAML SP or use Entra External ID as an upstream OIDC provider to Authelia (Authelia → Entra OpenID Connect upstream) |
| Conditional Access      | Keep Entra for M365/Azure-only workloads; don't route local-infra auth through cloud                                                       |
| Cold-tier backup auth   | Use AKV for emergency break-glass credentials only                                                                                         |

To federate Authelia ↔ Entra ID (optional):

```yaml
# In authelia/app/resources/configuration.yaml — add under identity_providers.oidc.cors
# or under a future "upstream" OIDC block (Authelia 4.39+)
identity_providers:
    oidc:
        # ... existing config
# Upstream / social login support requires Authelia 4.39+
# See: https://www.authelia.com/configuration/identity-providers/openid-connect/provider/
```

---

## Azure Key Vault — Required Secrets

All secrets are stored in the `keyvault-kube` AKV under two secret objects:
`lldap` and `authelia` and `freeradius`.

### `lldap` secret (JSON blob)

```json
{
    "LLDAP_LDAP_USER_PASS": "<lldap admin password — 32+ char>",
    "LLDAP_JWT_SECRET": "<random hex, 32+ bytes>",
    "LLDAP_KEY_SEED": "<random hex, 32+ bytes>",
    "LLDAP_SMTP_OPTIONS__PASSWORD": "<smtp-relay password if required>"
}
```

### `authelia` secret (JSON blob)

```json
{
    "AUTHELIA_OIDC_HMAC_SECRET": "<random hex, 32+ bytes>",
    "AUTHELIA_OIDC_ISSUER_PRIVATE_KEY": "<RSA-4096 PEM private key>",
    "AUTHELIA_JWT_SECRET": "<random hex, 32+ bytes>",
    "AUTHELIA_SESSION_SECRET": "<random hex, 32+ bytes>",
    "AUTHELIA_STORAGE_ENCRYPTION_KEY": "<random hex, 32+ bytes>",
    "AUTHELIA_DB_PASSWORD": "<postgres authelia user password>",
    "AUTHELIA_LDAP_PASSWORD": "<authelia LLDAP service account password>",
    "AUTHELIA_SMTP_PASSWORD": "<smtp relay password if required>",
    "AUTHELIA_OIDC_CLIENT_PROXMOX_SECRET": "<random hex, 32+ bytes>",
    "AUTHELIA_OIDC_CLIENT_GRAFANA_SECRET": "<random hex, 32+ bytes>",
    "AUTHELIA_OIDC_CLIENT_NETBOX_SECRET": "<random hex, 32+ bytes>"
}
```

### `freeradius` secret (JSON blob)

```json
{
    "FREERADIUS_LDAP_PASSWORD": "<freeradius LLDAP service account password>",
    "FREERADIUS_NAS_SECRET_OPNSENSE": "<shared secret for OPNsense, 16+ chars>",
    "FREERADIUS_NAS_SECRET_OMADA": "<shared secret for Omada, 16+ chars>",
    "FREERADIUS_NAS_SECRET_LOCALHOST": "<shared secret for localhost health probes, 16+ chars>"
}
```

### Generating secrets

```bash
# Random hex (32 bytes)
openssl rand -hex 32

# RSA-4096 key for OIDC
openssl genrsa -out oidc.key 4096
cat oidc.key  # paste as AUTHELIA_OIDC_ISSUER_PRIVATE_KEY

# Upload to AKV
az keyvault secret set \
  --vault-name keyvault-kube \
  --name lldap \
  --value "$(cat lldap.json)"
```

---

## First-Deploy Bootstrap Checklist

1. **Create AKV secrets** (see above) before Flux reconciles the manifests.
2. **Create PostgreSQL database** for Authelia:
    ```bash
    kubectl exec -n database \
      $(kubectl get pod -n database -l cnpg.io/cluster=postgres16,cnpg.io/instanceRole=primary -o name) \
      -- psql -U postgres -c "
        CREATE DATABASE authelia;
        CREATE USER authelia WITH PASSWORD '<AUTHELIA_DB_PASSWORD>';
        GRANT CONNECT ON DATABASE authelia TO authelia;
        \c authelia
        GRANT CREATE ON SCHEMA public TO authelia;
        GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authelia;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO authelia;
      "
    ```
3. **Deploy LLDAP** first (authelia + freeradius depend on it).
4. **Create LLDAP service accounts** via the LLDAP web UI:
    - `authelia` (member of `lldap_strict_readonly`)
    - `freeradius` (member of `lldap_strict_readonly`)
    - `sssd` (member of `lldap_strict_readonly`, for Linux host integration)
5. **Create LLDAP groups**: `admins`, `users`, `radius-users`, `guests`.
6. **Deploy Authelia** — verify at https://auth.homeops.ca.
7. **Deploy FreeRADIUS** — test with:
    ```bash
    kubectl exec -n auth deploy/freeradius -- \
      radtest <lldap-username> <password> 127.0.0.1 0 "$NAS_SECRET_LOCALHOST"
    ```
8. **Configure OPNsense** RADIUS server (see above).
9. **Configure Omada** WPA-Enterprise SSID (see above).
10. **Add Proxmox/Grafana/NetBox OIDC** realms (see above).
11. **Test SSH key auth** on a Linux host with SSSD.

---

## Related Issues / Tracking

- **Issue #3064** — Centralized auth for device access
- **Issue #3054** — VLAN interfaces (dependency for Talos→LLDAP connectivity)
- `docs/OOB-MANAGEMENT.md` — references Authelia/LLDAP for PiKVM SSO
