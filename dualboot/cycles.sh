#!/bin/bash
# Repeat: switch to Ubuntu Touch, check, switch to Debian, check.  cycles.sh ROUNDS
cd "$(dirname "$(realpath "$0")")"
go() { # FROM-ssh TO-ssh NAME
	T=$SECONDS; timeout 10 ../../vendor_boot/$1 "sudo switch-system $3" >/dev/null 2>&1; sleep 15
	for i in $(seq 60); do timeout 5 ../../vendor_boot/$2 true 2>/dev/null && break; sleep 1; done; R=$((SECONDS-T))
	echo "$3 answers after $R s: $(timeout 60 ../../vendor_boot/$2 'for i in $(seq 50); do ps -eo args | grep -qE "^(/usr/bin/)?lomiri( |$)" && break; sleep 1; done; echo "root $(findmnt -no SOURCE /), interface $(ps -eo args | grep -cE "^(/usr/bin/)?lomiri( |$)"), $(systemd-analyze | grep -oE "= .*"), failed: $(systemctl --failed --no-legend | grep -oE "[a-z-]+\.service" | tr "\n" " "), ext4 errors: $(sudo dmesg | grep -ciE "ext4.*error|I/O error|mmcblk2.*error")"')"
}
for r in $(seq "${1:-1}"); do go tssh utssh ubuntu-touch; go utssh tssh debian; done
