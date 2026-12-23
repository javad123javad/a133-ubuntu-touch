#!/bin/bash
# From a running Ubuntu Touch (or Debian): restart into Debian on the SD card, then switch to Ubuntu Touch. restart.sh LOG
cd "$(dirname "$(realpath "$0")")"
if ../vendor_boot/utssh true 2>/dev/null; then (sleep 1; ../vendor_boot/utssh 'sudo systemctl reboot') >/dev/null 2>&1 & fi
SECS=75 ../vendor_boot/boot_sd.sh "$1" 2>&1 | tail -4
for i in $(seq 1 30); do ../vendor_boot/tssh true 2>/dev/null && break; sleep 2; done
../vendor_boot/tssh 'uname -r; grep Cma /proc/meminfo; lsmod | grep pvr | head -1'; date +%T; ./start.sh; date +%T
