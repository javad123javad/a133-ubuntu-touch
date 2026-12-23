# Mind logo: remove the background, enlarge with smooth edges, split into mark / name / tagline (transparent PNGs)
from PIL import Image, ImageFilter
K=8; S=2.5                                   # work at 8x, final size 2.5x (650 px wide)
i=Image.open('mind-original.png').convert('RGB'); W,H=i.size
bg=i.getpixel((W-2,2)); print('background',bg)
px=i.load()
def part(box,name,colour=None):
    x0,y0,x1,y1=box; w,h=x1-x0,y1-y0; c=i.crop(box)
    # coverage: how far a pixel is from the background, relative to the ink colour near it
    inkc=[min(c.getdata(),key=sum)] if colour else None
    a=Image.new('L',(w,h)); q=a.load(); p=c.load()
    for y in range(h):
        for x in range(w):
            r,g,b=p[x,y]
            if colour: ink=inkc[0]; d=sum(bg)-(r+g+b); f=sum(bg)-sum(ink)
            else: d=bg[0]-r; f=bg[0]-60       # the mark: its red is always low
            q[x,y]=max(0,min(255,int(255*d/f)))
    A=a.resize((w*K,h*K),Image.LANCZOS).filter(ImageFilter.GaussianBlur(K*0.35)).point(lambda v:max(0,min(255,int((v-128)*4+128))))
    if colour: rgb=Image.new('RGB',A.size,colour)
    else:                                     # spread the mark's colours outwards so edges keep them, then enlarge
        m=c.copy(); s=a.point(lambda v:255 if v>235 else 0); base=m.copy()
        for _ in range(12):
            n=base.load(); o=s.load(); nb=base.copy(); ns=s.copy(); u=nb.load(); t=ns.load()
            for y in range(h):
                for x in range(w):
                    if not o[x,y]:
                        l=[n[X,Y] for X,Y in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=X<w and 0<=Y<h and o[X,Y]]
                        if l: u[x,y]=tuple(sum(v)//len(l) for v in zip(*l)); t[x,y]=255
            base,s=nb,ns
        rgb=base.resize(A.size,Image.BICUBIC).filter(ImageFilter.GaussianBlur(K*0.4))
    o=rgb.convert('RGBA'); o.putalpha(A); o=o.resize((round(w*S),round(h*S)),Image.LANCZOS); o.save(name); print(name,o.size); return o
def split():                                  # empty columns and rows give the borders of the three parts
    ink=lambda x,y: sum(bg)-sum(px[x,y])>60
    cols=[any(ink(x,y) for y in range(H)) for x in range(W)]; print('ink columns',''.join('#' if c else '.' for c in cols))
    print('rows right of the mark',''.join('#' if any(ink(x,y) for x in range(85,W)) else '.' for y in range(H)))
split()
if __name__=='__main__':
    m=part((0,0,82,H),'mark.png'); n=part((86,0,W,73),'name.png',(255,255,255)); t=part((86,73,W,H),'tagline.png',(190,200,215))
    f=Image.new('RGB',(800,460),(10,12,20)); x,y=75,100
    f.paste(m,(x,y),m); f.paste(n,(x+round(86*S),y),n); f.paste(t,(x+round(86*S),y+round(73*S)),t); f.save('preview.png')
