# usage: xz -dc IMAGE.raw.xz | unpack.py OUT START_SECTOR SECTORS : writes one partition as a sparse file
import os,sys
out,start,n=sys.argv[1],int(sys.argv[2])*512,int(sys.argv[3])*512
i=sys.stdin.buffer; B=1<<20; left=start
while left:
    d=i.read(min(B,left)); assert d; left-=len(d)
z=bytes(4096); used=0; done=0
with open(out,'wb') as f:
    f.truncate(n)
    while done<n:
        d=i.read(min(B,n-done))
        if not d: sys.exit('short input')
        if d.count(0)!=len(d):
            for k in range(0,len(d),4096):
                c=d[k:k+4096]
                if c!=z[:len(c)]: f.seek(done+k); f.write(c); used+=len(c)
        done+=len(d)
        if done%(256<<20)==0:
            s=os.statvfs(out)
            if s.f_bavail*s.f_frsize<4<<30: sys.exit(f'stopped: disk nearly full at {done>>20} MiB')
print('data',used>>20,'MiB of',n>>20)
