# Split the mark into its three pieces, write the Plymouth theme images, the kernel's still logo and a preview animation
from PIL import Image, ImageDraw
import sys
ROT=sys.argv[1]; T=f'theme-{ROT}/mind/'   # up | cw | ccw: how the logo is turned on the portrait screen
import os; os.makedirs(T,exist_ok=True)
m=Image.open('mark.png'); n=Image.open('name.png'); t=Image.open('tagline.png')
def rgb0(i): return i
a=m.getchannel('A').point(lambda v:255 if v>8 else 0); parts=[]
for y in range(m.height):
    for x in range(m.width):
        if a.getpixel((x,y))==255:
            k=100+len(parts)*20; ImageDraw.floodfill(a,(x,y),k); mask=a.point(lambda v,k=k:255 if v==k else 0)
            if sum(mask.histogram()[255:])>500:
                p=m.copy(); al=m.getchannel('A').copy(); al.paste(0,mask=mask.point(lambda v:255-v)); p.putalpha(al); b=mask.getbbox(); parts.append((b[0],p.crop(b),b))
parts.sort(key=lambda p:(p[0],p[2][1]==0)); print([(p[2]) for p in parts])
LW,LH,O=650,258,215; SW,SH=800,1280
W,H=(SW,SH) if ROT=='up' else (SH,SW); X=(W-LW)//2; Y=(H-LH)//2
def turn(im,x,y):                       # place on the turned canvas -> image and place on the real screen
    if ROT=='cw': return im.transpose(Image.ROTATE_270),SW-y-im.height,x
    if ROT=='ccw': return im.transpose(Image.ROTATE_90),y,SH-x-im.width
    return im,x,y
DX,DY={'up':(0,1),'cw':(-1,0),'ccw':(1,0)}[ROT]
P=[turn(p,X+b[0],Y+b[1]) for _,p,b in parts]; N=turn(n,X+O,Y); G=turn(t,X+O,Y+182)
s='# Mind boot animation: the three pieces of the mark rise one after another, again and again\ncx = Window.GetWidth() / 2; cy = Window.GetHeight() / 2;\nWindow.SetBackgroundTopColor(0, 0, 0); Window.SetBackgroundBottomColor(0, 0, 0);\n'
for k,(im,x,y) in enumerate(P): im.save(f'{T}part{k}.png'); s+=f'p[{k}].s = Sprite(Image("part{k}.png")); p[{k}].x = cx + ({x-SW//2}); p[{k}].y = cy + ({y-SH//2});\n'
for nme,(im,x,y) in (('name',N),('tagline',G)): im.save(T+nme+'.png'); s+=f'{nme} = Sprite(Image("{nme}.png")); {nme}.SetPosition(cx + ({x-SW//2}), cy + ({y-SH//2}), 1);\n'
s+="""time = 0;
fun refresh() {
  time++;                                   # 50 steps a second
  for (i = 0; i < 3; i++) {
    f = time % 130 - 30 - i * 12;           # hold, then piece after piece
    if (f < 0) { o = 1; d = 0; if (f > -12) o = -f / 12; }
    else { v = f / 22; if (v > 1) v = 1; o = v; d = (1 - v) * (1 - v) * 60; }
    p[i].s.SetPosition(p[i].x + d * (DX), p[i].y + d * (DY), 1); p[i].s.SetOpacity(o);
  }
}
Plymouth.SetRefreshFunction(refresh);
""".replace('DX',str(DX)).replace('DY',str(DY))
open(T+'mind.script','w').write(s)
open(T+'mind.plymouth','w').write('[Plymouth Theme]\nName=Mind\nDescription=Animated Mind logo\nModuleName=script\n\n[script]\nImageDir=/usr/share/plymouth/themes/mind\nScriptFile=/usr/share/plymouth/themes/mind/mind.script\n')
def frame(time):
    f0=Image.new('RGB',(SW,SH))
    for i,(im,x,y) in enumerate(P):
        f=time%130-30-i*12; o=1;d=0
        if f<0:
            if f>-12:o=-f/12
        else: v=min(1,f/22); o=v; d=(1-v)**2*60
        f0.paste(im.convert('RGB'),(round(x+d*DX),round(y+d*DY)),im.getchannel('A').point(lambda v:int(v*o)))
    for im,x,y in (N,G): f0.paste(im,(x,y),im)
    return f0
w,h=(LW,LH) if ROT=='up' else (LH,LW); c=((SW-w)//2,(SH-h)//2,(SW+w)//2,(SH+h)//2)
still=frame(0).crop(c).quantize(224,dither=0).convert('RGB')
with open(f'kernel_logo_{ROT}.ppm','w') as f: f.write(f'P3\n{still.width} {still.height}\n255\n'+'\n'.join('%d %d %d'%q for q in still.getdata())+'\n')
sh=Image.new('RGB',(400,640)); sh.paste(frame(50).resize((400,640))); sh.save(f'sheet_{ROT}.png'); print(ROT,still.size,[p[1:] for p in P])
