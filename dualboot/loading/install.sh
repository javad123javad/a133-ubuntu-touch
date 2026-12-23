#!/bin/sh
# As root on Ubuntu Touch, in the folder with the files: put the Mind logo on the loading page
set -e
P=/usr/bin/lomiri-system-compositor-spinner
[ -e $P.original ] || dpkg-divert --local --divert $P.original --rename --add $P
install -d /usr/share/mind-spinner /usr/local/libexec; install -m644 logo.png background.png /usr/share/mind-spinner/; install -m644 mind-spinner.yaml /etc/deviceinfo/devices/
python3 -I - $P.original /usr/local/libexec/mind-spinner <<'Y'
import sys,os
d=open(sys.argv[1],'rb').read()
for a,b in ((b'/usr/share/backgrounds/lomiri-default-background.png',b'/usr/share/mind-spinner/background.png'),(b'/usr/share/ubuntutouch-artwork/ubuntu_touch_logo_dark.png',b'/usr/share/mind-spinner/logo.png')):
    assert d.count(a+b'\0')==1; d=d.replace(a+b'\0',b.ljust(len(a),b'\0')+b'\0')
os.path.exists(sys.argv[2]) and os.unlink(sys.argv[2])
open(sys.argv[2],'wb').write(d); os.chmod(sys.argv[2],0o755)
Y
install -m755 spinner.sh $P
