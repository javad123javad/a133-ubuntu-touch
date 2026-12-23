# tap.py X Y: one finger tap through a virtual 800x1280 touch screen (test tool, run as root)
import os,sys,struct,fcntl,time
x,y=map(int,sys.argv[1:]); f=os.open('/dev/uinput',os.O_WRONLY|os.O_NONBLOCK); io=lambda r,v:fcntl.ioctl(f,r,v)
for e in (0,1,3): io(0x40045564,e)
io(0x40045565,0x14a); io(0x4004556e,1)
for a,m in ((0,799),(1,1279),(0x2f,4),(0x35,799),(0x36,1279),(0x39,65535)):
    io(0x40045567,a); fcntl.ioctl(f,0x401c5504,struct.pack('<Hxxiiiiii',a,0,0,m,0,0,(12 if a in (0,1,0x35,0x36) else 0)))
fcntl.ioctl(f,0x405c5503,struct.pack('<HHHH80sI',3,1,1,1,b'test-touch',0)); io(0x5501,0); time.sleep(3)
def ev(*l):
    for t,c,v in l: os.write(f,struct.pack('<qqHHi',0,0,t,c,v))
ev((3,0x2f,0),(3,0x39,7),(3,0x35,x),(3,0x36,y),(1,0x14a,1),(3,0,x),(3,1,y),(0,0,0)); time.sleep(0.12)
ev((3,0x39,-1),(1,0x14a,0),(0,0,0)); time.sleep(1)
