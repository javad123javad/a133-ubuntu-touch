# Ubuntu Touch on an Allwinner A133 tablet (Memopad T4)

Experimental. Starts UBports' 24.04 PDK image (see `SOURCE`) from a file on the Debian card, with a mainline kernel.
Written with the help of an AI (Claude).

- `setup.sh` + `files/`: our settings; `start.sh`: switch from Debian to Ubuntu Touch; `try.sh`, `shot.sh`: tests
- `mesa/`: Mesa 26.3.3 for Mir 1.8. `mir-egl.patch` is UBports' (see `mesa/SOURCE`); `port_mir.py` moves it to 26.3,
  `add_pbuffer.py` adds offscreen surfaces, `zink_ro_fd.py` fixes a buffer leak,
  `small_windows.py` makes windows below 800x600 possible (questions for permissions never appeared)
  `stale_access.py` and `split_invalidate.py` keep the depth buffer when a render pass is split (missing text in Qt Quick apps);
  `split_test.c` checks it. `shadow_recursion.py` stops an endless loop that crashed the browser; `shadow_test.c` checks it
- `mesa/fence_test.c`: finish signals for other programs (browser video); the fix is in the a133-img-pvr repository
- `sound/headphone_icon.c`: headphone icon in the top bar while headphones are plugged in; built copy in `files/usr/local/lib`
- `navbar/`: back, home and recent apps at the bottom of the screen, as on Android (Settings > Gestures > "Buttons at the
  bottom" turns it off; hidden in full screen and on the lock screen). Copy the folder to the tablet and run `install.sh`
  there as root; `install.sh remove` puts the original files back. Run it again after a system update that replaced them.
  Home puts all apps aside and shows the main screen, pressed again the app list ("Home opens the app list" in the same
  place skips the main screen). Back sends the back key. For apps to get it, two things were missing: a name for the key
  (`lomiri/qtmir-back-key.patch`, needs the built qtmir module) and "back" in the list of keys that apps know
  (`app_keys.py`, run by `install.sh`). The browser and the toolkit's back arrow react to it; on the first page
  they leave to the main screen (`showMinimized()`). Other apps have to listen for `Qt.Key_Back` and do the same. Needs
  `lomiri/qtmir-minimize.patch`, see below.
  The same patch makes the top bar readable in bright light: bar 28 instead of 24 pixels, icons 20 instead of 16 and drawn
  twice (solid lines), bolder text, and 448 instead of 320 pixels for the icons (those that do not fit are hidden).
- `lomiri/`: two fixes for window buffers that stayed after an app was closed. `qtmir-prompt-race.patch` shows questions
  for permissions reliably. `mir-nested-auth-fd.patch` (Mir 1.8.3; `patch_mir.py`
  makes the same change in the two built files), `qtmir-orphaned-textures.patch` (qtmir 0.7.2; built with `make_root.sh` and
  `build_qtmir.sh` in `gpu_ddk/lomiri_build`), `swap.sh` installs on the tablet and goes back if Lomiri does not start.
  `qtmir-minimize.patch` (library `libqt5mir1server.so.1`, built with `build_server.sh`): an app that minimized its own window
  and was opened again could end Lomiri (failed assertion), and with several apps open Mir brought a minimized one back

Works: display, GPU, touch, on-screen keyboard, Wi-Fi, speaker, Bluetooth scanning. Not yet: starting without a PC,
screen off, pairing.

Not included, and needed: the tablet's firmware, the GPU driver files and the Bluetooth loader `files/usr/sbin/xr829_bt_up`.
SSH access and passwordless sudo are meant for development: change them for everyday use.

## Sleep

`auto-sleep.service` puts the tablet to sleep 10 s after the screen went off. It stays awake while a PC is connected over USB,
somebody is logged in over SSH, sound is playing, or an app or program asks for it. The power button and alarms wake it.
`journalctl -u auto-sleep` shows how long it slept, what woke it and what that cost the battery.
Bluetooth is off during the sleep; its firmware is loaded again when the screen comes on (ready after about 10 s).

Ubuntu Touch stops every app that is not in front, also when the screen is locked. The browser is excepted, so that web radio plays on
(user setting; the Music app is excepted from the start):

    gsettings set com.canonical.qtmir lifecycle-exempt-appids "['music.ubports', 'morph-browser']"

The tablet itself still goes to sleep when no sound plays. Back to normal: `gsettings reset com.canonical.qtmir lifecycle-exempt-appids`.

## Volume sliders

`sound/volume_sliders.c` (preloaded into the sound menu's service, like the headphone icon) changes two things:
- The low end is louder: volume = 25 % + 0.75 x slider for anything above 0, so 16 % is -26 dB, not -48 dB. 0 and 100 % stay.
- "Ringtones and notifications" has its own slider below the main one. The main slider and the volume buttons stay on music, also while
  nothing plays; alarms and calls take them over while they sound. Key clicks are not covered.

`sound/volume_sliders_test.sh [volume_sliders.so]` tests it on the tablet with its own silent sound server. To switch it off, take
`volume_sliders.so` out of `/etc/systemd/user/ayatana-indicator-sound.service.d/add-ons.conf` and log in again.

On a Bluetooth speaker with its own volume, the slider sets that volume (0-100 %): `sound/module-speaker-volume.c`, a PulseAudio module.
Without it two volumes add up, and nothing is heard below the top of the slider. The tablet's own level comes back when the speaker leaves.
`build_speaker_volume.sh` builds it against PulseAudio 16.1's source; it goes to `/usr/lib/pulse-16.1+dfsg1/modules/` (built copy in `files`). `etc/pulse/a133.pa`
loads it; another PulseAudio version leaves it out and has to be built for. `speaker_volume_test.sh` tests it on the tablet without a sound.

## USB: files, serial port, charging

`usb-moded` (own program, speaks usb-moded's D-Bus language) switches the port; choose in Settings > USB. SSH works in every mode.
- File transfer (normal mode): MTP by `umtp-responder` (Ubuntu package; its own service is masked) as `tablet-mtp.service`. Shows
  Documents, Downloads, Music, Pictures, Videos, Ketab's Books if there, and the SD card; nothing else of the home folder. Files
  appear when the tablet is unlocked and stay until the cable is pulled. Needs the kernel fix "do not throw away received packets".
- `umtprd` 1.3.10 crashes on its mount command while the PC has no MTP session open (after an eject, or right after a start), and a
  command left in its message queue crashes the next start too. So `usb-moded` starts it with the files already shown if the tablet
  is unlocked, empties the queue before each start, and starts it again if an unlock hits the crash (USB is gone for 2 s then).
- `no_inotify` is set: `umtprd` holds its lock while it reports a change on the tablet, until the PC reads the report. Calibre never
  does, so everything stopped. Cost: the PC shows changes made on the tablet only after connecting again.
- `NOT_SHARED` in `usb-moded` lists cards that are not shown; now the fake SD card 5DC4-4000.
- Serial port: as before. Charging only: just the network for SSH.
- Settings page: name of the third choice changed with `dpkg-divert`.

Start an own Qt program over SSH (Qt Creator: run environment and arguments): `XDG_RUNTIME_DIR=/run/user/32011`,
`DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/32011/bus`, `MIR_SOCKET=/run/user/32011/mir_socket`, `QT_QPA_PLATFORM=ubuntumirclient`,
argument `--desktop_file_hint=/home/phablet/.local/share/applications/NAME.desktop` (the file has to exist).

## Sign when the charger is plugged in

`charge-sign.service`: the screen comes on and a soft sound plays (not in silent mode) when a plug goes in. repowerd has this too, but
only when the battery changes from "discharging" to "charging", which can come late or not at all.

Languages: `/etc/locale.gen` holds only fa_IR, en_US, nl_BE, fr_BE, de_BE (the full list: `/etc/locale.gen.before`).
