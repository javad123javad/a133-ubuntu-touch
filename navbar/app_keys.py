#!/usr/bin/env python3
"""Apps (mirclient platform plugin of Qt 5 and 6) know a fixed list of keys, without "back". Two entries of that list are the
same (Mode_switch); this turns the second one into XF86Back -> Qt::Key_Back.
python3 -I app_keys.py IN OUT      Written by an AI (Claude). Exit 3: nothing written, already done. 1: not a list we know."""
import struct, sys
e = lambda sym, key: struct.pack('<II', sym, key)
MODE, BACK = e(0xff7e, 0x0100117e), e(0x1008ff26, 0x01000061)
d = open(sys.argv[1], 'rb').read()
if d.count(MODE + BACK) == 1: sys.exit(3)
if d.count(MODE + MODE) != 1 or d.count(e(0xff1b, 0x01000000)) != 1: sys.exit('no list of keys as expected: nothing written')
open(sys.argv[2], 'wb').write(d.replace(MODE + MODE, MODE + BACK))
