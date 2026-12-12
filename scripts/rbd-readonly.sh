#!/usr/bin/env bash
set -euo pipefail

fix="${1:-0}"
if [[ "$#" -gt 1 || ! "$fix" =~ ^[01]$ ]]; then
    echo "Usage: $0 [0|1] (0 lists; 1 requests Pod remount remediation)" >&2
    exit 2
fi

require_healthy_ceph() {
    local health
    if ! health="$(kubectl -n rook-ceph exec deploy/rook-ceph-tools -- ceph health)"; then
        echo "REFUSING to remediate: cannot verify Ceph health." >&2
        return 1
    fi
    if [[ "$health" != "HEALTH_OK" ]]; then
        echo "REFUSING to remediate: Ceph is not HEALTH_OK." >&2
        return 1
    fi
}

if [[ "$fix" == "1" ]]; then
    require_healthy_ceph
fi

found=0
pods_to_delete=()
for node in 51 52 53 54 55 56; do
    if ! mounts="$(talosctl -n "192.168.42.$node" read /proc/mounts)"; then
        echo "Cannot read mounts on k8s0$((node - 50)); scan incomplete." >&2
        exit 1
    fi
    candidates="$(awk '
        $1 ~ /^\/dev\/rbd/ && $4 ~ /(^|,)emergency_ro(,|$)/ {
            if (match($2, /pvc-[0-9a-f-]+/)) print substr($2, RSTART, RLENGTH)
            else print "unmapped:" $2
        }' <<<"$mounts" | sort -u)"
    for pv in $candidates; do
        if [[ ! "$pv" =~ ^pvc-[0-9a-f-]+$ ]]; then
            echo "Cannot map emergency_ro mount to a Kubernetes PV: $pv" >&2
            exit 1
        fi
        found=1
        if ! ref="$(kubectl get pv "$pv" -o jsonpath='{.spec.claimRef.namespace}/{.spec.claimRef.name}')"; then
            echo "Cannot resolve claim for $pv; scan incomplete." >&2
            exit 1
        fi
        ns="${ref%%/*}"
        claim="${ref#*/}"
        if [[ "$ref" != */* || -z "$ns" || -z "$claim" ]]; then
            echo "PV $pv has no complete claim reference." >&2
            exit 1
        fi
        if ! pods="$(kubectl get pods -n "$ns" -o json)"; then
            echo "Cannot list Pods for $ref; scan incomplete." >&2
            exit 1
        fi
        pod="$(jq -er --arg claim "$claim" '[.items[] |
            select(any(.spec.volumes[]?; .persistentVolumeClaim.claimName == $claim)) |
            .metadata.name][0] // ""' <<<"$pods")"
        echo "k8s0$((node - 50))  $ref  pod=${pod:-<none>}"
        if [[ "$fix" == "1" ]]; then
            if [[ -z "$pod" ]]; then
                echo "Cannot remediate $ref: no owning Pod found." >&2
                exit 1
            fi
            pods_to_delete+=("$ns/$pod")
        fi
    done
done

if [[ "$found" == "0" ]]; then
    echo "No emergency_ro volumes found."
fi

# Complete the scan before any Pod deletion, then recheck the storage gate.
if [[ "$fix" == "1" && "${#pods_to_delete[@]}" -gt 0 ]]; then
    require_healthy_ceph
    while IFS=/ read -r ns pod; do
        kubectl delete pod -n "$ns" "$pod" --wait=false
    done < <(printf '%s\n' "${pods_to_delete[@]}" | sort -u)
fi
