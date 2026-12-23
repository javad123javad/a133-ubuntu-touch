#!/bin/sh
# On the tablet: cycles.sh APPID N: start and close an app N times; buffer count and dead DRM clients after each. The screen must be on
# (sudo repowerd-cli display on), or the app draws nothing.
export XDG_RUNTIME_DIR=/run/user/32011 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/32011/bus
A=$1; c() { echo "$(sudo tail -1 /sys/kernel/debug/dma_buf/bufinfo), dead clients $(sudo grep -c unknown /sys/kernel/debug/dri/0/clients)"; }
echo "before: $(c)"
for i in $(seq $2); do lomiri-app-launch $A >/dev/null 2>&1 & sleep ${T:-3}; o=$(c); systemctl --user stop "lomiri-app-launch--application-click--$A--.service"; sleep ${W:-0.8}; echo "$i open: $o | closed: $(c)"; done
