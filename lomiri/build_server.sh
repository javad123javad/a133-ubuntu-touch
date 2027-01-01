#!/bin/bash
# Build only qtmir's server library (window management), without and with qtmir-minimize.patch, in root/ (after build_qtmir.sh, which leaves root/src/b).
# Result: out/libqt5mir1server.so.1 and out/server.unchanged.so (to compare with the tablet's own)
cd "$(dirname "$(realpath "$0")")"; mkdir -p out
tar -c --exclude=.git qtmir | mmdebstrap --unshare-helper sh -ec '
tar -C root/src -x --no-same-owner
for d in null zero urandom random; do [ -e root/dev/$d ] || : > root/dev/$d; mount --bind /dev/$d root/dev/$d; done
mount -t proc proc root/proc 2>/dev/null || mount --rbind /proc root/proc
exec chroot root /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root LANG=C.UTF-8 sh -ec "
cd /src; export DEB_BUILD_MAINT_OPTIONS=hardening=+all; T=\$(ninja -C b -t targets all | grep -oE \"[^ ]*libqt5mir1server\\.so[.0-9]*\" | head -1); echo target \$T
# the unpacked file can be older than what was compiled before
touch qtmir/src/platforms/mirserver/wrappedwindowmanagementpolicy.cpp
L=\$(cd qtmir; dpkg-buildflags --get LDFLAGS)
cmake -S qtmir -B b -DCMAKE_SHARED_LINKER_FLAGS=\"\$L -Wl,-z,start-stop-visibility=hidden\" >/dev/null
ninja -C b \$T; strip --strip-unneeded -o /src/server.new.so b/\$T
cd qtmir; patch -Rp1 < /src/qtmir/minimize.patch; touch src/platforms/mirserver/wrappedwindowmanagementpolicy.cpp; cd ..
ninja -C b \$T; strip --strip-unneeded -o /src/server.orig.so b/\$T; chmod 644 /src/server.*.so"'
cp root/src/server.new.so out/libqt5mir1server.so.1 && cp root/src/server.orig.so out/server.unchanged.so && ls -l out
