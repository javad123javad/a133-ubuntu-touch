#!/bin/sh
# Wait for Ubuntu Touch to answer, then keep it from sleeping and collect its log
cd "$(dirname "$(realpath "$0")")/../vendor_boot"
for i in $(seq 1 600); do
	if ping -c 1 -W 1 10.55.0.1 >/dev/null 2>&1; then
		timeout 40 ./utssh 'sudo sh -c "touch /run/keep; systemctl stop repowerd; mkdir -p /etc/systemd/system/repowerd.service.d; cat > /etc/systemd/system/repowerd.service.d/no-sleep.conf; mount -t tmpfs none /sys/power; systemctl daemon-reload; sync"; echo CAUGHT; uptime' < ../ubuntu_touch/files/etc/systemd/system/repowerd.service.d/no-sleep.conf 2>&1 | tee /dev/stderr | grep -q CAUGHT && { date +%T; exit 0; }
	fi
	sleep 1
done
echo "not reached"; exit 1
