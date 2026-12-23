#!/bin/bash
# Picture of what Ubuntu Touch shows (its own screen copy): shot.sh OUT.png
T="$(dirname "$(realpath "$0")")/../vendor_boot/utssh"; R=$(mktemp)
timeout 30 "$T" 'sudo PVR_I_WANT_A_BROKEN_VULKAN_DRIVER=1 timeout 12 mirscreencast -m /run/mir_socket -n 2 -f /tmp/shot.raw >/dev/null 2>&1; sudo cat /tmp/shot.raw; sudo rm -f /tmp/shot.raw' > "$R"
python3 -I - "$R" "$1" <<'EOP'
import sys
from PIL import Image
d=open(sys.argv[1],'rb').read(); n=800*1280*4
if len(d)<n: sys.exit('no picture (%d bytes)'%len(d))
r,g,b,_=Image.frombytes('RGBA',(800,1280),d[-n:]).split(); im=Image.merge('RGB',(b,g,r)); im.save(sys.argv[2]); print('picture range',im.getextrema())
EOP
rm -f "$R"
