#!/bin/bash
# As root on Debian started from the SD card. ERASES THE eMMC. Layout, file systems, boot files, boot loader (/tmp/ub.bin).
set -eo pipefail
D=/dev/mmcblk2; export PATH=/usr/sbin:/usr/bin:/sbin:/bin
[ "$(cat /sys/block/mmcblk2/device/type)" = MMC ]; [ "$(cat /sys/block/mmcblk2/device/name)" = SCA32G ]; [ "$(blockdev --getsz $D)" = 61079552 ]
case $(findmnt -no SOURCE /) in /dev/mmcblk0p2|rescue) ;; *) echo "start the tablet from the card or the rescue system first"; exit 1;; esac
! grep -q mmcblk2 /proc/mounts; [ "$(sha256sum < /tmp/ub.bin | cut -c1-64)" = "$1" ]
mkdir -p /run/udev/rules.d; echo "# off for the installation" > /run/udev/rules.d/60-emmc-readonly.rules; udevadm control --reload
for b in /dev/mmcblk2 /dev/mmcblk2p*; do blockdev --setrw $b; done
blkdiscard -f $D || true; dd if=/dev/zero of=$D bs=1M count=16 conv=fsync status=none; dd if=/dev/zero of=$D bs=512 seek=$((61079552-2048)) count=2048 conv=fsync status=none
printf 'label: dos\nlabel-id: 0xa1330002\nstart=16MiB, size=512MiB, type=83, bootable\nstart=528MiB, size=9GiB, type=83\nstart=9744MiB, type=83\n' | sfdisk -q --wipe always $D
udevadm settle; for b in /dev/mmcblk2 /dev/mmcblk2p?; do blockdev --setrw $b; done; sfdisk -l $D
mke2fs -q -F -t ext4 -O ^has_journal,^metadata_csum,^metadata_csum_seed,^orphan_file,^64bit -L boot ${D}p1
mke2fs -q -F -t ext4 -L debian ${D}p2; mke2fs -q -F -t ext4 -O ^orphan_file,^metadata_csum_seed -L ubuntu-touch ${D}p3
mkdir -p /mnt/b; mount ${D}p1 /mnt/b; mkdir -p /mnt/b/extlinux
cp /boot/Image /boot/sun50i-a133-memopad-t4.dtb /mnt/b/; cp /boot/Image.old /mnt/b/ 2>/dev/null || cp /boot/Image /mnt/b/Image.old; cp /boot/a133.dtb.old /mnt/b/ 2>/dev/null || cp /boot/sun50i-a133-memopad-t4.dtb /mnt/b/a133.dtb.old
A="rootwait rw console=tty0 console=ttyS0,115200 earlycon cma=256M clk_ignore_unused panic=10 loglevel=5"
e() { printf 'label %s\n\tmenu label %s\n\tkernel /%s\n\tfdt /%s\n\tappend root=PARTUUID=a1330002-%s %s\n' "$1" "$2" "$3" "$4" "$5" "$A"; }
{ printf 'default ubuntu-touch\ntimeout 10\n'; e debian "Debian 13" Image sun50i-a133-memopad-t4.dtb 02; e ubuntu-touch "Ubuntu Touch" Image sun50i-a133-memopad-t4.dtb 03
e previous "Debian 13, previous kernel" Image.old a133.dtb.old 02; } > /mnt/b/extlinux/extlinux.conf
sync; umount /mnt/b
dd if=/tmp/ub.bin of=$D bs=512 seek=16 conv=fsync,notrunc status=none; echo 3 > /proc/sys/vm/drop_caches
[ "$(dd if=$D bs=512 skip=16 count=2048 status=none | head -c "$(stat -c %s /tmp/ub.bin)" | sha256sum | cut -c1-64)" = "$1" ]; echo "layout and boot loader written and verified"
