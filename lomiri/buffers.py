# On the tablet, sudo python3 -I buffers.py: which process holds which window buffer (dma-buf), and the total
import os,re,collections
h=collections.defaultdict(lambda: collections.Counter())
for p in os.listdir('/proc'):
    if not p.isdigit(): continue
    try: c=open(f'/proc/{p}/comm').read().strip(); fds=os.listdir(f'/proc/{p}/fd')
    except OSError: continue
    for f in fds:
        try:
            if 'dmabuf' in os.readlink(f'/proc/{p}/fd/{f}'): h[os.stat(f'/proc/{p}/fd/{f}').st_ino][f'{c}:{p}']+=1
        except OSError: pass
    try:
        for l in open(f'/proc/{p}/maps'):
            if 'dmabuf' in l: h[int(l.split()[4])][f'map-{c}:{p}']+=1
    except OSError: pass
t=open('/sys/kernel/debug/dma_buf/bufinfo').read()
for m in re.finditer(r'^(\d{8})\t\S+\t\S+\t(\d+)\t(\S+)\t(\d+)',t,re.M):
    i=int(m[4]); print(i,int(m[1]),'refs',int(m[2]),m[3],dict(h.get(i,{})))
print(t.strip().splitlines()[-1])
