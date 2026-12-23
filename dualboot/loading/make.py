# Mind logo for the Ubuntu Touch loading page (the program turns it itself), and its black background
from PIL import Image  # note: ubuntu_touch/shot.sh showed red and blue swapped until 2026-12-23; the screen is right
import sys; sys.path.insert(0,'.')
B='../bootlogo/'; m,n,t=(Image.open(B+f) for f in ('mark.png','name.png','tagline.png'))
o=Image.new('RGBA',(650,258),(0,0,0,0))
for im,p in ((m,(0,0)),(n,(215,0)),(t,(215,182))): o.alpha_composite(im,p)

o.save('loading/logo.png'); Image.new('RGB',(64,64)).save('loading/background.png')
