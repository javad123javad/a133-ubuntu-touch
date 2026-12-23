#!/bin/bash
# As root on Debian (card): Ubuntu Touch from its file to eMMC partition 3, without crash dumps and test helpers
export PATH=/usr/sbin:/usr/bin:/sbin:/bin; set -eo pipefail; S=/mnt/s; T=/mnt/t;  udevadm settle; blockdev --setrw /dev/mmcblk2 /dev/mmcblk2p3; mkdir -p $S $T; mountpoint -q $S || mount -o loop,ro,noload /ut/root.ext4 $S; mountpoint -q $T || mount -o noatime /dev/mmcblk2p3 $T
touch $T/.w; rm $T/.w; tar -C $S --one-file-system --acls --xattrs --xattrs-include='*' --numeric-owner --exclude='./core.*' --exclude='./home/phablet/core.*' --exclude=./lost+found --exclude='./opt/mesa26.no*' --exclude=./var/log/memguard.log --exclude=./etc/systemd/system/test-deadline.service -cf - . | tar -C $T --acls --xattrs --xattrs-include='*' --numeric-owner -xpf -
echo 'PARTUUID=a1330002-03 / ext4 noatime 0 1' > $T/etc/fstab
rm -f $T/etc/udev/rules.d/60-emmc-readonly.rules $T/etc/systemd/system/sysinit.target.wants/{memguard,test-deadline}.service $T/etc/systemd/system/memguard.service $T/usr/local/sbin/memguard
sync; a=$(cd $S; find . -xdev -not -path './core.*' -not -path './home/phablet/core.*' -not -path './lost+found*' -not -path './opt/mesa26.no*' | wc -l); b=$(cd $T; find . -xdev -not -path './lost+found*' | wc -l); echo "files: source $a, copy $b"
df -h $T | tail -1; umount $S $T; echo "COPY-DONE"
