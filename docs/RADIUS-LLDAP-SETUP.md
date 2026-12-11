# RADIUS / LLDAP integration

This guide describes the checked-in configuration, not commissioned device
access. It does not authorize changes to firewalls, switches, access points,
NAS services, accounts or group membership.

## Current deployment

- [FreeRADIUS HelmRelease](../kubernetes/apps/auth/freeradius/app/helmrelease.yaml):
  LAN LoadBalancer `192.168.69.132`, authentication `1812/UDP`, accounting
  `1813/UDP`, with the original client source IP preserved by
  `externalTrafficPolicy: Local`.
- [Client configuration](../kubernetes/apps/auth/freeradius/app/resources/clients.conf):
  the allowed NAS source addresses and their environment-variable secret names.
- [LDAP module](../kubernetes/apps/auth/freeradius/app/resources/ldap.conf):
  `lldap.auth.svc.cluster.local:3890`, base DN `dc=homeops,dc=ca`, using the
  existing FreeRADIUS LDAP bind identity.
- [Default site](../kubernetes/apps/auth/freeradius/app/resources/default.conf):
  the actual authorization and authentication processing.
- [ExternalSecret](../kubernetes/apps/auth/freeradius/app/externalsecret.yaml):
  Azure Key Vault JSON fields mapped into `freeradius-secret`.

The files are assembled into the stable `freeradius-config` ConfigMap by the
app's native Kustomize generator. Moving the files does not change the RADIUS
service, backend, credentials, clients or authorization behaviour. Authentik
browser SSO has not migrated this LDAP/RADIUS path.

## Configured NAS clients and shared secrets

| Client           | Allowed source IP | Container environment variable | Field in the `freeradius` vault JSON |
| ---------------- | ----------------- | ------------------------------ | ------------------------------------ |
| gw01             | `192.168.42.2`    | `NAS_SECRET_GW01`              | `FREERADIUS_NAS_SECRET_GW01`         |
| gw02             | `192.168.42.3`    | `NAS_SECRET_GW02`              | `FREERADIUS_NAS_SECRET_GW02`         |
| core01           | `192.168.42.4`    | `NAS_SECRET_CORE01`            | `FREERADIUS_NAS_SECRET_CORE01`       |
| omada            | `192.168.99.240`  | `NAS_SECRET_OMADA`             | `FREERADIUS_NAS_SECRET_OMADA`        |
| omada-controller | `192.168.69.130`  | `NAS_SECRET_OMADA`             | `FREERADIUS_NAS_SECRET_OMADA`        |
| localhost        | `127.0.0.1`       | `NAS_SECRET_LOCALHOST`         | `FREERADIUS_NAS_SECRET_LOCALHOST`    |

These are configured client addresses, not proof of each device's live source
address. In particular, the CARP VIP `192.168.42.1` is not a configured client.
Confirm the actual packet source before changing either the device or the
allowlist.

The vault secret is named **`freeradius`** in **`keyvault-kube`**; the table's
last column lists JSON fields inside that secret, not separate vault secrets.
The LDAP bind password similarly comes from `FREERADIUS_LDAP_PASSWORD` and is
mapped to `LDAP_BIND_PASSWORD`.

An authorized operator can retrieve just the required field, for example:

```sh
az keyvault secret show --vault-name keyvault-kube --name freeradius --query value -o tsv |
  jq -er '.FREERADIUS_NAS_SECRET_GW01'
```

Treat that output as a credential. Do not paste it into chat, commit it, enable
shell tracing or copy all clients' secrets into a device configuration.

## What readiness does and does not prove

The [readiness probe](../kubernetes/apps/auth/freeradius/app/resources/readiness.sh)
sends a deliberately invalid localhost authentication request using the
configured localhost shared secret. It requires a verified `Access-Reject`
and fails on an invalid reply authenticator or an unexpected `Access-Accept`.
It does not print the request or the secret.

```sh
kubectl -n auth exec deploy/freeradius -- /bin/sh /etc/freeradius/readiness.sh
```

That proves the local RADIUS processing path and signed negative response.
It does **not** prove:

- a successful real-user LDAP authentication;
- device reachability, actual NAS source address or accounting;
- group membership or privilege mapping;
- a configured and trusted EAP/certificate path;
- successful WiFi association, VLAN assignment or recovery.

The current default site contains no `radius-users` authorization condition.
Do not treat membership in that group as an enforced restriction, or infer
current memberships from a documentation table.

PAP, CHAP, MS-CHAP and EAP blocks appearing in the site are not evidence that
every method works with this LDAP backend. Do not select MSCHAPv2 or
PEAP-MSCHAPv2 as a supposedly verified default, or weaken client certificate
validation to make a test pass. Validate the chosen method separately.

## OPNsense acceptance

For an approved device-change window:

1. Retain and test a local break-glass administrator and record rollback.
2. Confirm whether the request comes from gw01 or gw02 and use its matching
   secret from the table.
3. Configure the candidate RADIUS server at `192.168.69.132`, with the intended
   authentication/accounting ports and a separately validated protocol.
4. Use the device's authentication tester with an approved test identity.
5. Test invalid credentials, the intended role restrictions, privilege mapping
   and accounting where required.
6. Only after those checks pass, consider selecting RADIUS for the intended
   WebGUI or VPN service.

Do not switch the production authentication source just because the Pod is
Ready or a UDP port probe reports no error.

## Omada / WPA-Enterprise acceptance

Use the configured Omada source address and `FREERADIUS_NAS_SECRET_OMADA`.
Before any production SSID change, verify the EAP method, server certificate
chain, client trust and the LDAP authentication path on an approved isolated
test. Require both successful authentication and rejection of an unauthorized
identity, then verify the intended group/role/VLAN behaviour.

Controller administration and WiFi authentication are separate integrations.
An Authentik browser/SAML login does not commission RADIUS or WPA-Enterprise.
Keep existing local recovery access.

## Synology and other NAS clients

No Synology RADIUS client is currently listed in the configuration. Adding one
requires an approved source address, its own vault field and ExternalSecret
mapping, a bounded client configuration change, and device-side acceptance.

DSM/SMB directory integration is a separate project from VPN authentication.
Do not expose a new LDAP LoadBalancer, choose an unused-looking IP, bind DSM
with a personal administrator account, or assume POSIX user/group compatibility
from this guide. Verify schema, UID/GID and existing file ownership before any
approved directory migration.

## Completion checklist

- [ ] Existing local recovery access and rollback are tested.
- [ ] Actual NAS source IP matches a configured client.
- [ ] Only the intended client's current shared secret is installed.
- [ ] The chosen protocol and required certificate validation are verified.
- [ ] An approved identity succeeds; invalid and unauthorized identities fail.
- [ ] Required privilege, group, VLAN and accounting behaviour is measured.
- [ ] Existing LDAP consumers and storage ownership remain unaffected.

Until those checks pass, describe the deployment as RADIUS-ready, not the
device integration as commissioned.
