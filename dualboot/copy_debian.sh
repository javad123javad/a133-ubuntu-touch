#!/bin/bash
# As root on Ubuntu Touch started from the eMMC, card in: Debian from the card to eMMC partition 2
export PATH=/usr/sbin:/usr/bin:/sbin:/bin; set -eo pipefail; S=/mnt/s; T=/mnt/t
[ "$(readlink -f /dev/disk/by-partuuid/a1330002-03)" = "$(findmnt -no SOURCE /)" ]
mkdir -p $S $T; mount -o ro,noload /dev/mmcblk0p2 $S; mount -o noatime /dev/disk/by-partuuid/a1330002-02 $T; touch $T/.w; rm $T/.w
tar -C $S --one-file-system --acls --xattrs --xattrs-include='*' --numeric-owner --exclude=./ut --exclude=./lost+found --exclude='./var/cache/apt/*' -cf - . | tar -C $T --acls --xattrs --xattrs-include='*' --numeric-owner -xpf -
printf 'PARTUUID=a1330002-02 / ext4 defaults,noatime 0 1\nPARTUUID=a1330002-01 /boot ext4 defaults,noatime 0 2\ntmpfs /tmp tmpfs mode=1777,nosuid,nodev 0 0\n' > $T/etc/fstab
rm -f $T/etc/udev/rules.d/60-emmc-readonly.rules; sync
a=$(cd $S; find . -xdev -not -path './ut' -not -path './ut/*' -not -path './lost+found*' -not -path './var/cache/apt/*' | wc -l); b=$(cd $T; find . -xdev -not -path './lost+found*' | wc -l); echo "files: source $a, copy $b (source has 1 more: the write protection rule)"
df -h $T | tail -1; umount $S $T; echo COPY-DONE
