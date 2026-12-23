#!/bin/sh
# Switch the running tablet from Debian to the Ubuntu Touch copy in /ut/root.ext4 (same kernel, until the next restart)
cd "$(dirname "$(realpath "$0")")/../vendor_boot"
./tssh 'sudo sh -c "/ut/ut.sh umount; losetup -j /ut/root.ext4; mkdir -p /run/nextroot; mount -o loop,noatime /ut/root.ext4 /run/nextroot && [ -x /run/nextroot/usr/lib/systemd/systemd ] && sync && findmnt /run/nextroot && systemd-run --on-active=2 systemctl soft-reboot"' || exit 1
sleep 15; for i in $(seq 1 45); do ./utssh true 2>/dev/null && { echo "Ubuntu Touch answers after $((15+i*2)) s"; exit 0; }; sleep 2; done; echo "no answer from Ubuntu Touch"; exit 1
