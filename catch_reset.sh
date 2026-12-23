#!/bin/bash
# Wait (up to 50 minutes) for the user to reset the tablet, then start Debian from the SD card
cd "$(dirname "$(realpath "$0")")/../vendor_boot"
timeout 3000 python3 -I to_fel.py 2990 || { echo "no reset seen"; exit 1; }
SECS=75 ./boot_sd.sh "$1"; for i in $(seq 1 20); do ./tssh uptime && exit 0; sleep 2; done; exit 1
