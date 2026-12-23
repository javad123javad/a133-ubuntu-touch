# usage: ser.py SECONDS [TEXT]: send a line to the serial console, print what comes back (repeats counted)
import os,sys,termios,time,select,re,collections
fd=os.open('/dev/ttyUSB0',os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
a=termios.tcgetattr(fd); a[0]=0;a[1]=0;a[2]=termios.CS8|termios.CREAD|termios.CLOCAL;a[3]=0;a[4]=a[5]=termios.B115200
termios.tcsetattr(fd,termios.TCSAFLUSH,a); os.write(fd,(' '.join(sys.argv[2:])+'\n').encode())
t=time.time(); b=b''
while time.time()-t<float(sys.argv[1]):
    if select.select([fd],[],[],0.3)[0]: b+=os.read(fd,65536)
L=[re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]','',l) for l in b.decode(errors='replace').replace('\r','\n').split('\n') if l.strip()]
c=collections.Counter(re.sub(r'\[ *[\d.]+\]','',l) for l in L); print(len(b),'bytes',len(L),'lines')
seen=set()
for l in L:
    k=re.sub(r'\[ *[\d.]+\]','',l)
    if k not in seen: seen.add(k); print(l[:170],f'  x{c[k]}' if c[k]>1 else '')
