# Debian and Ubuntu Touch on the tablet's internal storage

**`install_emmc_1.sh` erases the whole eMMC, Android included.** Make a backup first. It refuses any other storage chip,
and only runs from Debian started from the SD card.

- `install_emmc_1.sh SHA256`: partitions, boot menu, and our U-Boot (`/tmp/ub.bin`, built with
  `CONFIG_SPL_IMAGE_TYPE_SUNXI_TOC0` and your own key) at sector 16
- `copy_ut.sh`: Ubuntu Touch from its file on the card; `copy_debian.sh`: Debian, run from Ubuntu Touch
- `common/`: files for both systems: `switch-system debian|ubuntu-touch`, its dialog, and the boot animation.
  Debian also needs `qmlscene`, `plymouth`, `plymouth-themes` and the files in `debian/`
- `switch-to-*.desktop`: the app icons, each for the *other* system's `/usr/share/applications`
- `loading/`: the Mind logo on Ubuntu Touch's loading page (`install.sh` on the tablet)
- `card/start-ut`: starts Ubuntu Touch from its file on the card, without Debian
- `cycles.sh`, `tap.py`, `sensor.sh`: tests

The SD card starts first when it holds U-Boot, so it can rescue a tablet whose eMMC does not start.

# Boot logo (`../bootlogo`)

`make_logo.py`, then `make_theme.py up|cw|ccw` (`cw` is used). The kernel shows `kernel_logo_cw.ppm` through
`CONFIG_LOGO_LINUX_CLUT224_FILE`; Plymouth then plays the animation. The Mind logo is not covered by any licence here.
