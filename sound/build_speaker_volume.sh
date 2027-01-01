#!/bin/bash
# build_speaker_volume.sh PULSE_SOURCE LIBS OUT_FOLDER: PULSE_SOURCE = pulseaudio 16.1 with Ubuntu's patches (apt source pulseaudio),
# LIBS = folder with the tablet's libpulsecore-16.1.so, libpulsecommon-16.1.so and libpulse.so.0
set -e
C=$(mktemp -d); trap 'rm -rf "$C"' EXIT
printf "#define %s\n" "PACKAGE \"pulseaudio\"" "PACKAGE_VERSION \"16.1\"" "HAVE_ATOMIC_BUILTINS 1" "HAVE_ATOMIC_BUILTINS_MEMORY_MODEL 1" "HAVE_STD_BOOL 1" > "$C/config.h"
echo "typedef struct lt__handle *lt_dlhandle;" > "$C/ltdl.h"	# all that PulseAudio's headers need of libtool
mkdir "$C/pulse"
sed 's/@PA_MAJOR@/16/;s/@PA_MINOR@/1/;s/@PA_API_VERSION@/12/;s/@PA_PROTOCOL_VERSION@/35/' "$1/src/pulse/version.h.in" > "$C/pulse/version.h"
for m in speaker-volume fake-speaker; do	# the second one only for speaker_volume_test.sh
	aarch64-linux-gnu-gcc -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -shared -fPIC -s -D_GNU_SOURCE -DHAVE_CONFIG_H -I"$C" -I"$1/src" -I"$1/src/modules" \
		-o "$3/module-$m.so" "$(dirname "$0")/module-$m.c" -L"$2" -l:libpulsecore-16.1.so -l:libpulsecommon-16.1.so -l:libpulse.so.0 -Wl,--allow-shlib-undefined
done
