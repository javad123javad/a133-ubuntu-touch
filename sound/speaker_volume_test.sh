#!/bin/bash
# speaker_volume_test.sh DIR: DIR has module-speaker-volume.so and module-fake-speaker.so. Own silent sound server, nothing is heard or kept.
# "sent" = level of the sound that reaches the speaker (1.00 = full), "speaker" = the speaker's own volume.
[ -n "$IN" ] || IN=1 exec dbus-run-session -- bash "$0" "$@"
D=$(realpath "$1"); T=$(mktemp -d); export XDG_RUNTIME_DIR=$T HOME=$T XDG_CONFIG_HOME=$T PULSE_SERVER=unix:$T/native DBUS_SYSTEM_BUS_ADDRESS=unix:path=$T/none
trap 'kill $(jobs -p) 2>/dev/null; rm -rf "${T:?}"' EXIT
server() {
	pulseaudio -n -p "$D:$(echo /usr/lib/pulse-*/modules)" --daemonize=no --use-pid-file=no --exit-idle-time=-1 -vvv -L "module-native-protocol-unix socket=$T/native auth-anonymous=1" \
		-L "module-stream-restore restore_device=false restore_muted=false" -L "module-null-sink sink_name=tablet" -L "module-speaker-volume api=fake" 2>>$T/log & PA=$!
	for i in $(seq 40); do pactl info >/dev/null 2>&1 && break; sleep .1; done; }
connect() {	# the speaker's volume
	pactl load-module module-null-sink sink_name=spk "sink_properties='device.api=fake bluetooth.protocol=a2dp_sink'" >$T/id
	pactl set-sink-volume spk $1; pactl load-module module-fake-speaker spk >$T/id2; pactl set-default-sink spk; }
disconnect() { pactl unload-module $(cat $T/id2); pactl set-default-sink tablet; pactl unload-module $(cat $T/id); }
tone() { python3 -c "
import math,array,sys
b=array.array('h',(int(3276*math.sin(i*2*math.pi*441/44100)) for i in range(44100))).tobytes()
while 1: sys.stdout.buffer.write(b)" 2>/dev/null | pacat --property=media.role=$1 --latency-msec=60 --rate=44100 --channels=1 2>/dev/null & sleep .8; }
idx() { pactl list sink-inputs | awk -v r="$1" '/^Sink Input/{n=substr($3,2)} index($0,"media.role = \""r"\"")' RS='' FS='\n' | sed -n 's/^Sink Input #//p' | tail -1; }
slider() { local v=${1%\%}; pactl set-sink-input-volume $(idx multimedia) $((v ? 25 * 655 + v * 491 + 9 : 0)); }	# as the slider of volume_sliders.c: 25 % + 0.75 x
stop() { pkill -P $$ pacat; sleep .5; }
peak() { timeout ${2:-0.6} parec -d $1.monitor --format=s16le --rate=44100 --channels=1 --latency-msec=30 2>/dev/null | python3 -c "
import sys,array
d=sys.stdin.buffer.read(); a=array.array('h',d[:len(d)//2*2]); print('%.3f'%(max(map(abs,a),default=0)/3276))"; }
show() { sleep .9; local s=tablet; pactl list short sinks | grep -q spk && s=spk
	echo "$1: music $(pactl list sink-inputs | awk '/^Sink Input/{m=0} /Volume:/{v=$5} /media.role = "multimedia"/{print v}' | tail -1), on $s $(pactl list sinks | awk -v s=$s '/Name:/{on=($2==s)} on&&/^\tVolume:/{print $5}'), sent $(peak $s)"; }
server; tone multimedia; slider 18%; show "tablet, slider 18 %"
connect 40%; show "speaker (40 %) connected"
slider 70%; show "slider to 70 %"
slider 20%; show "slider to 20 %"
slider 1%; show "slider to 1 %"
slider 0%; show "slider to 0"
pactl set-sink-volume spk 55%; show "speaker's button to 55 %"
(for k in 90 30 80 20 100 10 60 35 75 25; do sleep .25; slider $k%; done) & J=$!; echo "10 quick jumps: loudest sent $(peak spk 3.2) (never above 1)"; wait $J; show "after them (25 %)"
tone alert; pactl set-sink-input-volume $(idx alert) 100%; echo "alert at 100 % with the music: sent $(peak spk) (two full tones: at most 2)"; stop
tone multimedia; show "next station"
stop; tone multimedia; disconnect & J=$!; echo "while disconnecting: loudest on the tablet $(peak tablet 1.5) (its own 38 %: 0.055)"; wait $J; show "speaker gone"
connect 90%; show "connected again at 90 %"; stop; disconnect; tone multimedia; show "left while nothing played"
connect 90%; sleep 1; stop; pactl list short sinks | grep -c spk >/dev/null; kill $PA; wait $PA 2>/dev/null; server; tone multimedia; show "sound server restarted without speaker"
kill -0 $PA && echo "server alive"; grep -iE "assert|segv|error" $T/log | grep -viE "dbus|bus|rtkit|realtime|cookie" | head -5
