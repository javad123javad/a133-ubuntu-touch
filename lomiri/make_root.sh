#!/bin/bash
# Ubuntu 24.04 arm64 root with UBports' packages, to build qtmir for Ubuntu Touch (no sudo; runs through qemu-user)
set -eu
cd "$(dirname "$(realpath "$0")")"
P=build-essential,cmake,ninja-build,pkg-config,quilt,python3,cmake-extras,googletest,libgtest-dev,liblomiri-content-hub-dev,libfontconfig1-dev
P=$P,libgles2-mesa-dev,libglib2.0-dev,libgsettings-qt-dev,liblttng-ust-dev,libmir1al-dev,libmir1common-dev,libmir1server-dev,libmir1wayland-dev
P=$P,libwayland-dev,libmtdev-dev,libprocess-cpp-dev,libqt5sensors5-dev,libqtdbusmock1-dev,libqtdbustest1-dev,liblomiri-app-launch-dev,libudev-dev
P=$P,liblomiri-api-dev,liblomiri-shell-api-dev,liblomiri-url-dispatcher-dev,libxkbcommon-dev,libxrender-dev,mir1-renderer-gl-dev,mir1test-dev
P=$P,qtbase5-dev,qtbase5-private-dev,qtdeclarative5-dev,qtdeclarative5-private-dev,uuid-dev,libboost-filesystem-dev,libboost-system-dev
K=$(mktemp -d); trap 'rm -r "$K"' EXIT; chmod 755 "$K"; install -m 644 ubports.gpg "$K/" # apt runs as another user, who cannot read below $HOME
mmdebstrap --mode=unshare --variant=apt --architectures=arm64 --include=$P --aptopt='Acquire::Languages "none"' noble root.tar \
  "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://ports.ubuntu.com/ubuntu-ports noble main universe" \
  "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://ports.ubuntu.com/ubuntu-ports noble-updates main universe" \
  "deb [signed-by=$K/ubports.gpg] http://repo.ubports.com/ 24.04-2.x main"
mkdir -p root; chmod 777 root; mmdebstrap --unshare-helper tar -C root -xf root.tar --exclude="./dev/*"
