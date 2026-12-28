#!/bin/bash
# volume_sliders_test.sh [volume_sliders.so]: the slider's service with its own silent sound server and session bus; no system bus, so nothing is saved.
[ "$1" = in ] || { T=$(mktemp -d); export T LIB=$1; XDG_RUNTIME_DIR=$T HOME=$T XDG_CONFIG_HOME=$T DBUS_SYSTEM_BUS_ADDRESS=unix:path=$T/none GSETTINGS_BACKEND=memory \
	PULSE_SERVER=unix:$T/native PULSE_DBUS_SERVER=unix:path=$T/dbus timeout 50 dbus-run-session -- bash "$0" in 2>&1 | grep -v "^$"; rm -rf "${T:?}"; exit; }
pulseaudio -n --daemonize=no --use-pid-file=no --exit-idle-time=-1 -L "module-native-protocol-unix socket=$T/native auth-anonymous=1" \
	-L "module-dbus-protocol access=local" -L "module-stream-restore restore_device=false restore_muted=false fallback_table=/etc/pulse/touch-stream-restore.table" -L "module-null-sink" 2>$T/pa.log & PA=$!
sleep 2; ls $T/pulse $T 2>/dev/null | grep -q dbus || grep -i dbus $T/pa.log
[ -e $T/dbus ] || ln -s $T/pulse/dbus-socket $T/dbus
LD_PRELOAD=$LIB /usr/libexec/ayatana-indicator-sound/ayatana-indicator-sound-service >$T/ind.log 2>&1 & I=$!
sleep 3
A="gdbus call --session -d org.ayatana.indicator.sound -o /org/ayatana/indicator/sound -m org.gtk.Actions"
slider() { $A.Describe volume | grep -oE "<[0-9.e-]+>" | tr -d '<>'; }
real() { pactl list sink-inputs | grep -oE "[0-9]+% / +[-0-9.inf]+ dB" | head -1; }
pacat --property=media.role=multimedia /dev/zero & P=$!
sleep 1.5		# the service only follows sounds that start after it
echo "at start: slider $(slider), real $(real)"
for s in 0.05 0.16 0.3 0.6 0.9 1.0 0.0; do $A.SetState volume "<$s>" "{}" >/dev/null; sleep .4; echo "slider to $s: shows $(slider), real $(real)"; done
$A.SetState volume "<0.3>" "{}" >/dev/null; sleep .4
echo "button up:   $($A.Activate scroll "[<1>]" "{}" >/dev/null; sleep .4; slider), $(real)"; echo "button down: $($A.Activate scroll "[<-1>]" "{}" >/dev/null; sleep .4; slider), $(real)"
echo "changed by another program to 44 %: $(pactl set-sink-input-volume $(pactl list sink-inputs short | cut -f1 | head -1) 44%; sleep .5; slider), $(real)"
alert() { pacat --property=media.role=alert /dev/zero & local q=$!; sleep 1; pactl list sink-inputs | grep -B30 'media.role = "alert"' | grep -oE "[0-9]+% / +[-0-9.inf]+ dB" | tail -1; kill $q; }
if [ -n "$LIB" ]; then
	echo "music real $(real); notifications slider $($A.Describe alert-volume | grep -oE "<[0-9.e-]+>")"
	$A.SetState alert-volume "<0.5>" "{}" >/dev/null; sleep .5; echo "notifications to 0.5: $($A.Describe alert-volume | grep -oE "<[0-9.e-]+>"), real $(alert); music still $(slider), $(real)"
	pactl list sink-inputs short >/dev/null; gdbus call --session -d org.ayatana.indicator.sound -o /org/ayatana/indicator/sound/phone -m org.gtk.Menus.Start "[0,1,2,3]" | grep -oE "'label': <'[^']*'>|'action': <'[^']*'>" | paste -sd' '
fi
kill $P; sleep 1; echo "nothing plays: shows $(slider)"; pacat --property=media.role=multimedia /dev/zero & P=$!; sleep 1.5; echo "playing again: shows $(slider), real $(real)"
kill $I; sleep .5; LD_PRELOAD=$LIB /usr/libexec/ayatana-indicator-sound/ayatana-indicator-sound-service >>$T/ind.log 2>&1 & I=$!; sleep 3; kill $P; sleep .5; pacat --property=media.role=multimedia /dev/zero & P=$!; sleep 4.5; echo "service restarted: shows $(slider), real $(real)"
grep -iE "critical|assert" $T/ind.log | sort | uniq -c | sort -rn | head -4 | cut -c1-200
kill $I $P $PA
