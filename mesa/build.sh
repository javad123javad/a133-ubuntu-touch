#!/bin/bash
# Mesa's Zink with EGL and GBM for Ubuntu Touch: as gl_build, plus Wayland windows, glvnd, drirc files, and the old
# EGL_WL_bind_wayland_display, the only way in which Mir 1.8 takes GPU buffers from apps.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"; SRC="$HERE/src"; B="$HERE/build-mir" # src is a worktree with UBports' Mir patch, moved to 26.3 by port_mir.py
W="$HERE/sysroot" # copy of debian/sysroot/root plus debs/
mkdir -p "$B"
cat > "$B/cross.ini" <<EOC
[binaries]
c = 'aarch64-linux-gnu-gcc'
cpp = 'aarch64-linux-gnu-g++'
ar = 'aarch64-linux-gnu-ar'
strip = 'aarch64-linux-gnu-strip'
pkg-config = 'pkg-config'
wayland-scanner = '/usr/bin/wayland-scanner'
[properties]
pkg_config_libdir = ['$W/usr/lib/aarch64-linux-gnu/pkgconfig', '$W/usr/share/pkgconfig']
sys_root = '$W'
[built-in options]
c_args = ['-include', '$HERE/oldlibm.h', '-isystem$W/usr/include']
cpp_args = ['-include', '$HERE/oldlibm.h', '-isystem$W/usr/include']
c_link_args = ['-Wl,-rpath-link,$W/usr/lib/aarch64-linux-gnu']
cpp_link_args = ['-Wl,-rpath-link,$W/usr/lib/aarch64-linux-gnu']
[host_machine]
system = 'linux'
cpu_family = 'aarch64'
cpu = 'cortex-a53'
endian = 'little'
EOC
[ -f "$B/build.ninja" ] || meson setup "$B" "$SRC" --cross-file "$B/cross.ini" --wrap-mode=nodownload \
  --prefix=/usr --libdir=lib/aarch64-linux-gnu -Dbuildtype=release -Db_ndebug=true \
  -Dplatforms=wayland,mir -Dlegacy-wayland=bind-wayland-display -Dgallium-drivers=zink -Dvulkan-drivers= -Dvulkan-layers= \
  -Degl=enabled -Dgbm=enabled -Dglx=disabled -Dopengl=true -Dgles1=disabled -Dgles2=enabled \
  -Dglvnd=enabled -Dllvm=disabled -Dzstd=disabled -Dtools= -Dvideo-codecs= -Dlibunwind=disabled \
  -Dvalgrind=disabled -Dxmlconfig=enabled -Dexpat=enabled -Dperfetto=false \
  -Dallow-fallback-for=libdrm --force-fallback-for=expat,libdrm,zlib \
  -Dlibdrm:default_library=static -Dexpat:default_library=static -Dzlib:default_library=static
nice ninja -C "$B"
O="$HERE/out/opt/mesa26"; G="$HERE/out/usr/lib/aarch64-linux-gnu/gbm"; rm -rf "$HERE/out"; mkdir -p "$O" "$G"; S="aarch64-linux-gnu-strip --strip-unneeded"
$S -o "$O/libEGL_mesa.so.0" "$B/src/egl/libEGL_mesa.so.0.0.0"; $S -o "$O/libgbm.so.1" "$B/src/gbm/libgbm.so.1.0.0"
$S -o "$O/libgallium-26.3.3.so" "$B/src/gallium/targets/dri/libgallium-26.3.3.so"; $S -o "$G/dri_gbm.so" "$B/src/gbm/backends/dri/dri_gbm.so"
cp -L "$W/usr/lib/aarch64-linux-gnu/libwayland-client.so.0" "$O/" # 1.23: Ubuntu Touch's 1.22 lacks one function
