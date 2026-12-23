#!/bin/bash
# Restart Ubuntu Touch's display and tell how far Lomiri gets: try.sh [SECONDS]
cd "$(dirname "$(realpath "$0")")/../vendor_boot"; timeout 100 ./utssh "bash -s ${1:-25}" <<'EOS' 2>&1 | cut -c1-190
U="sudo -u phablet XDG_RUNTIME_DIR=/run/user/32011"; sudo systemctl stop lightdm; sleep 1; sudo systemctl reset-failed; $U systemctl --user reset-failed 2>/dev/null; S=$(date +%s); sudo systemctl start lightdm
for i in $(seq 1 $1); do $U systemctl --user -q is-active lomiri-full-greeter lomiri-full-shell 2>/dev/null && break; sleep 1; done
echo "greeter $($U systemctl --user is-active lomiri-full-greeter), shell $($U systemctl --user is-active lomiri-full-shell), after $(( $(date +%s)-S )) s"
ps -eo pid,user,pcpu,rss,etimes,args --sort=-pcpu | grep -E "[l]omiri --mode|[l]omiri -|[m]aliit-server|[l]omiri-system-comp" | cut -c1-120
$U journalctl --user -b --no-pager -o cat -u "lomiri-full*" --since "@$S" | grep -vE "FINISHME|xtensions|not a conformant" | tail -30
sudo tail -4 /var/log/lightdm/unity-system-compositor.log; sudo journalctl -k -b --no-pager -o cat --since "@$S" | grep -vE "mv64|audit" | tail -5; free -m | sed -n 2p
EOS
