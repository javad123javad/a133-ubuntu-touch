#!/usr/bin/env python3
"""What mir-nested-auth-fd.patch does, for the built Mir of Ubuntu Touch 24.04-2.x, without building Mir. Both files are needed.
python3 -I patch_mir.py IN OUT     IN: libmir1server.so.53 or mir1/server-platform/graphics-mesa-kms.so.16
Written by an AI (Claude). Refuses any other build of the two. Version: 1.8.3-0ubports1+0~20260922183534.3+ubports24.04.2~1.gbp5e637d"""
import hashlib, sys
KNOWN = { # sha256: (place, old, new); in these files, code addresses are file offsets
    # cb_fd(): bl Fd(IntOwnedFd)@plt -> bl Fd(int)@plt, which closes the handle at the end; both take the number in w1
    '86fec11056878dfac0e04d69fc0b256d5e5148392cfa82f564fe53b056ffe863': (0x1c4508, 0x69be0, 0x67f80),
    # GBMPlatform(): do not drop the temporary Fd (bl shared_ptr release -> nop), so that its handle stays open as before
    'cef5842032ef626963db147342d7f135f847fa00202ea64b4268dd5c133c5925': (0x366cc, 0x13d54, None)}
def word(at, target): return (0xd503201f if target is None else 0x94000000 | (target - at) >> 2 & 0x3ffffff).to_bytes(4, 'little')
d = bytearray(open(sys.argv[1], 'rb').read()); k = KNOWN.get(hashlib.sha256(d).hexdigest())
if not k: sys.exit('not a known build (updated, or patched already): nothing written')
at, old, new = k; assert d[at:at + 4] == word(at, old)
d[at:at + 4] = word(at, new); open(sys.argv[2], 'wb').write(d)
