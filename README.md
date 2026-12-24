# Ubuntu Touch on an Allwinner A133 tablet (Memopad T4)

Experimental. Starts UBports' 24.04 PDK image (see `SOURCE`) from a file on the Debian card, with a mainline kernel.
Written with the help of an AI (Claude).

- `setup.sh` + `files/`: our settings; `start.sh`: switch from Debian to Ubuntu Touch; `try.sh`, `shot.sh`: tests
- `mesa/`: Mesa 26.3.3 for Mir 1.8. `mir-egl.patch` is UBports' (see `mesa/SOURCE`); `port_mir.py` moves it to 26.3,
  `add_pbuffer.py` adds offscreen surfaces, `zink_ro_fd.py` fixes a buffer leak
- `lomiri/`: two fixes for window buffers that stayed after an app was closed. `mir-nested-auth-fd.patch` (Mir 1.8.3; `patch_mir.py`
  makes the same change in the two built files), `qtmir-orphaned-textures.patch` (qtmir 0.7.2; built with `make_root.sh` and
  `build_qtmir.sh` in `gpu_ddk/lomiri_build`), `swap.sh` installs on the tablet and goes back if Lomiri does not start

Works: display, GPU, touch, on-screen keyboard, Wi-Fi, speaker, Bluetooth scanning. Not yet: starting without a PC,
screen off, pairing.

Not included, and needed: the tablet's firmware, the GPU driver files and the Bluetooth loader `files/usr/sbin/xr829_bt_up`.
SSH access and passwordless sudo are meant for development: change them for everyday use.

## Sleep

`auto-sleep.service` puts the tablet to sleep 10 s after the screen went off. It stays awake while a PC is connected over USB,
somebody is logged in over SSH, sound is playing, or an app or program asks for it. The power button and alarms wake it.
`journalctl -u auto-sleep` shows how long it slept and what that cost the battery.
