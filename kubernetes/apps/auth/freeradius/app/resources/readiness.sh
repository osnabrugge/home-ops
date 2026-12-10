#!/bin/sh
set -eu

if [ -z "${NAS_SECRET_LOCALHOST:-}" ]; then
    echo "RADIUS readiness: localhost credential is missing" >&2
    exit 1
fi

status=0
response="$(
    printf 'User-Name = "__homeops_radius_readiness__"\nUser-Password = "not-a-real-password"\nMessage-Authenticator = 0x00\n' |
        radclient -x -r 1 -t 2 -S /proc/self/fd/3 127.0.0.1:1812 auth 2>&1 3<<EOF
$NAS_SECRET_LOCALHOST
EOF
)" || status=$?

# radclient expects an Accept and exits 1 for the deliberate Reject.
if [ "$status" -gt 1 ] ||
    ! printf '%s\n' "$response" | grep -q '^Received Access-Reject ' ||
    printf '%s\n' "$response" | grep -Eiq 'invalid .*authenticator|^Received Access-Accept '; then
    echo "RADIUS readiness: expected a verified Access-Reject" >&2
    exit 1
fi
