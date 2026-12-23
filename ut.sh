#!/bin/sh
# On the tablet, as root: ut.sh mount | umount | run COMMAND... : use the Ubuntu Touch system in /ut/root.ext4 beside Debian
R=/ut/root
case $1 in
mount) mkdir -p $R; mountpoint -q $R || mount -o loop,noatime /ut/root.ext4 $R
	for d in dev dev/pts dev/shm proc sys run; do mountpoint -q $R/$d || mount --bind /$d $R/$d; done ;;
umount) for d in run sys proc dev/shm dev/pts dev; do mountpoint -q $R/$d && umount $R/$d; done; umount $R ;;
run) shift; exec chroot $R /usr/bin/env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root LANG=C.UTF-8 PVR_I_WANT_A_BROKEN_VULKAN_DRIVER=1 "$@" ;;
esac
