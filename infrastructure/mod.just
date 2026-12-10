set default-script
set positional-arguments
set quiet
set script-interpreter := ['bash', '-euo', 'pipefail']
set shell := ['bash', '-euo', 'pipefail', '-c']

[private]
default:
    mise -C "{{ source_directory() }}" tasks ls

[doc('Switch KVM to a node')]
kvm-switch node:
    mise run //infrastructure:kvm-switch "$@"

[doc('Send Wake-on-LAN to a node via PiKVM')]
wol node:
    mise run //infrastructure:wol "$@"

[doc('Show which KVM port is active')]
kvm-active:
    mise run //infrastructure:kvm-active

[doc('Take a KVM screenshot')]
kvm-screenshot *args:
    mise run //infrastructure:kvm-screenshot "$@"

[doc('OCR the current KVM screen')]
kvm-ocr:
    mise run //infrastructure:kvm-ocr

[doc('Show PiKVM system info')]
kvm-info:
    mise run //infrastructure:kvm-info

[doc('Show PiKVM GPIO state')]
kvm-gpio:
    mise run //infrastructure:kvm-gpio

[doc('Power on a node via PDU')]
pdu-on node:
    mise run //infrastructure:pdu-on "$@"

[doc('Power off a node via PDU after confirmation')]
pdu-off node:
    mise run //infrastructure:pdu-off "$@"

[doc('Power cycle a node via PDU after confirmation')]
pdu-reboot node:
    mise run //infrastructure:pdu-reboot "$@"

[doc('Show PDU outlet status')]
pdu-status *node:
    mise run //infrastructure:pdu-status "$@"

[doc('PDU power cycle a Kubernetes node and wait for its Talos API port')]
hard-reboot node:
    mise run //infrastructure:hard-reboot "$@"

[doc('Switch KVM to a node and save a screenshot')]
console node:
    mise run //infrastructure:console "$@"

[doc('Deploy the Azure synthetic monitoring stack after confirmation')]
azure-synthetic-deploy:
    mise run //infrastructure:azure-synthetic-deploy

[doc('Show Azure month-to-date spend by meter')]
azure-cost:
    mise run //infrastructure:azure-cost
