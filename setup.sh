#!/bin/sh
# On the tablet, as root, with /ut/root mounted: our settings (stdin: tar of files/)
set -e
R=/ut/root; tar -xf - -C $R --no-same-owner --no-overwrite-dir; chmod 440 $R/etc/sudoers.d/phablet; chmod 755 $R/usr/local/sbin/*
K=$(uname -r); mkdir -p $R/usr/lib/modules $R/usr/lib/firmware; cp -a /usr/lib/modules/$K $R/usr/lib/modules/; cp -a /usr/lib/firmware/silead /usr/lib/firmware/xr829 $R/usr/lib/firmware/
[ -e /usr/lib/firmware/regulatory.db ] && cp -L /usr/lib/firmware/regulatory.db* $R/usr/lib/firmware/ || true
install -d -m700 -o 32011 -g 32011 $R/home/phablet/.ssh; install -m600 -o 32011 -g 32011 /home/user/.ssh/authorized_keys $R/home/phablet/.ssh/authorized_keys
/ut/ut.sh run sh -ec 'visudo -cq; systemctl -q enable gpu-access.service xr829-bluetooth.service; systemctl --global -q mask mtp-server-usb-moded-watcher.service; usermod -aG video lightdm; grep -q PVR_I /etc/environment || echo PVR_I_WANT_A_BROKEN_VULKAN_DRIVER=1 >> /etc/environment; grep -q GLIBC_TUN /etc/environment || echo GLIBC_TUNABLES=glibc.rtld.optional_static_tls=16384 >> /etc/environment; ssh-keygen -A >/dev/null; systemctl -q enable ssh.service systemd-networkd usb-gadget
rm -f /etc/systemd/system/ubports-pdk-mount.service; systemctl -q unmask sleep.target suspend.target; systemctl -q enable auto-sleep.service; systemctl -q mask hibernate.target hybrid-sleep.target suspend-then-hibernate.target systemd-networkd-wait-online.service ubports-pdk-mount adbd grub-common grub-initrd-fallback isc-dhcp-server isc-dhcp-server6 waydroid-container
systemctl -q disable keyd.service; dconf update; systemctl get-default'
rm -f $R/etc/dconf/db/local.d/00-ubports-pdk-no-screensaver; /ut/ut.sh run dconf update; du -sm $R/usr/lib/modules/$K | cut -f1
# Debian's tool (a133-debian): full-size wallpapers block Lomiri for seconds at every start and turn
[ ! -x /usr/local/sbin/shrink-wallpapers ] || /usr/local/sbin/shrink-wallpapers --root $R
