#!/bin/bash
# Build only qtmir's application module, in root/ (see make_root.sh). Result: out/libqtmirapplicationplugin.so
cd "$(dirname "$(realpath "$0")")"; mkdir -p out
rm -f out/*.so
tar -c --exclude=.git qtmir | mmdebstrap --unshare-helper sh -ec '
mkdir -p root/src; tar -C root/src -x --no-same-owner
for d in null zero urandom random; do [ -e root/dev/$d ] || : > root/dev/$d; mount --bind /dev/$d root/dev/$d; done
mount -t proc proc root/proc 2>/dev/null || mount --rbind /proc root/proc
exec chroot root /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root LANG=C.UTF-8 sh -ec "
cd /src; export DEB_BUILD_MAINT_OPTIONS=hardening=+all; F=\$(cd qtmir; dpkg-buildflags --get CXXFLAGS); L=\$(cd qtmir; dpkg-buildflags --get LDFLAGS)
cmake -G Ninja -S qtmir -B b -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_BUILD_TYPE=None -DCMAKE_CXX_FLAGS=\"\$F\" -DCMAKE_MODULE_LINKER_FLAGS=\"\$L\" -DCMAKE_SHARED_LINKER_FLAGS=\"\$L\" -DWITH_CONTENTHUB=ON -DWerror=OFF -DWITH_VALGRIND=OFF -DCMAKE_SKIP_RPATH=ON
ninja -C b qtmirapplicationplugin
strip --strip-unneeded -o /src/new.so \$(find b -name libqtmirapplicationplugin.so); chmod 644 /src/new.so"'
cp root/src/new.so out/libqtmirapplicationplugin.so && ls -l out
