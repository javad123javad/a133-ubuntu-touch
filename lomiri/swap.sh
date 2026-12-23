#!/bin/sh
# On the tablet, as root: swap.sh NEW=PLACE...  puts each NEW file at PLACE below /usr/lib/aarch64-linux-gnu, keeps the first
# original in /opt/lomiri-orig, restarts the display (closes open apps) and goes back by itself if Lomiri does not start.
L=/usr/lib/aarch64-linux-gnu; O=/opt/lomiri-orig; U=/run/user/32011; T=$(mktemp -d)
put() { install -m 644 "$1" "$2.tmp" && mv "$2.tmp" "$2"; } # mv: programs that run keep the old file
restart() { systemctl restart lightdm; sleep 3; for i in $(seq 40); do sleep 1; [ -S $U/wayland-0 ] && [ "$(sudo -u phablet XDG_RUNTIME_DIR=$U systemctl --user is-active lomiri-full-greeter)" = active ] && { echo "Lomiri up after $((i+3)) s"; return 0; }; done; return 1; }
for a in "$@"; do p=${a#*=}; mkdir -p "$O/$(dirname "$p")" "$T/$(dirname "$p")"; [ -e "$O/$p" ] || cp -a "$L/$p" "$O/$p"; cp -a "$L/$p" "$T/$p"; put "${a%%=*}" "$L/$p"; done
restart && { rm -r "$T"; exit 0; }
echo "Lomiri did not start: going back"; sudo -u phablet XDG_RUNTIME_DIR=$U journalctl --user -u lomiri-full-greeter --no-pager -o cat -n 25
for a in "$@"; do p=${a#*=}; put "$T/$p" "$L/$p"; done; restart; rm -r "$T"; exit 1
