import numpy as np
from PIL import Image,ImageFilter
B='/tmp/claude-0/s/371843600030/scratchpad/'
o=np.asarray(Image.open(B+'bl/nurse_d.png').convert('RGB')).astype('f4')/255;src=np.load(B+'gfx/skin_oldlady-skin+AO_png.npy').astype('f4');al=src[...,3]
H,W,_=o.shape;yy,xx=np.mgrid[0:H,0:W];u=xx/W;v=yy/H;r,g,b=o[...,0],o[...,1],o[...,2];lum=(o*[.3,.59,.11]).sum(-1)
navy=np.array([.078,.108,.150])
def put(m,c,ref):
    global o
    m=m[...,None] if m.ndim==2 else m;k=np.clip(lum/ref,.25,1.7)[...,None];o=o*(1-m)+np.array(c)*(.35+.65*k)*m
def soft(m,s=1.5):return np.asarray(Image.fromarray((m*255).astype('u1')).filter(ImageFilter.GaussianBlur(s))).astype('f4')/255
sl=(u>.255)&(u<.445)&(v<.495)&~((u<.30)&(v>.245)&(lum<.2));sl&=~((u<.287)&(v>.24));sl&=~((u>.421)&(v<.26))
put(soft(sl&(lum>.16)&(g>b)),navy,.60)
# high collar: skin of the chest and shoulders becomes dress, a linen band at the neck
rad=np.hypot((u-.706)/1.2,v-.175);neck=(u>.42)&(v>.245)&(v<.51)&~(np.hypot((u-.622)/.042,(v-.519)/.064)<1)&~((v>.398)&((u<.57)|(u>.845)))
ed=.006*np.sin(u*60)
put(soft(neck&(rad>.135+ed)),navy*1.0,.60);put(soft(neck&(rad>.112)&(rad<.137+ed)),(.60,.58,.50),.60)
r,g,b=o[...,0],o[...,1],o[...,2];pur=(r>g*1.35)&(b>g*1.25)&(v>.25)&(u<.99)&~((u>.6)&(v<.25));put(soft(pur),navy,.13)
# face: deeper sockets, mottled veins, dry dark mouth
def blob(cx,cy,rx,ry,c,s):
    global o
    m=np.exp(-(((u-cx)/rx)**2+((v-cy)/ry)**2)*1.4)[...,None]*s;o=o*(1-m)+o*np.array(c)*m
for cx in(.671,.741):blob(cx,.176,.024,.020,(.50,.36,.40),.55)
blob(.706,.217,.014,.010,(.40,.22,.22),.75)
for cx in(.655,.757):blob(cx,.222,.018,.034,(.70,.66,.70),.5)
rng=np.random.default_rng(5);im=Image.new('L',(W,H),0)
from PIL import ImageDraw
D=ImageDraw.Draw(im)
def vein(x,y,a,l,w):
    while l>0:
        a+=rng.normal(0,.28);x2,y2=x+np.cos(a)*9,y+np.sin(a)*9;D.line((x,y,x2,y2),fill=int(150*min(1,l/60+.3)),width=w);x,y=x2,y2;l-=9
        if rng.random()<.10 and l>40:vein(x,y,a+rng.choice([-.8,.8]),l*.6,1)
for s,cx in((-1,.655),(1,.757)):
    for k in range(6):vein(cx*W,(.165+.012*k)*H,(np.pi if s<0 else 0)+rng.normal(0,.7),rng.uniform(60,150),2)
    for k in range(3):vein((cx+s*.012)*W,.12*H,-np.pi/2+s*.5+rng.normal(0,.4),rng.uniform(80,150),2)
vm=np.asarray(im.filter(ImageFilter.GaussianBlur(1.6))).astype('f4')[...,None]/255*.42;o=o*(1-vm)+o*np.array([.50,.46,.66])*vm
# strands: colour under the cut-outs stays hair grey, no black fringe
c=(u>.69)&(u<.85)&(v>.52)&(v<.67);o=np.where((c&(al<.6))[...,None],np.array([.42,.42,.42]),o)
al2=np.where(c|((u>.6)&(u<.8)&(v<.065)),al,1.0)
o=np.clip(o,0,1);A=np.concatenate([o,al2[...,None]],-1);im=Image.fromarray((A*255+.5).astype('u1'),'RGBA')
im.save('/home/user/night-rounds/next/assets/nurse_d.webp',quality=84,alpha_quality=80,exact=True,method=5);im.convert('RGB').resize((1000,1000)).save('nd2.png')
import os;print(os.path.getsize('/home/user/night-rounds/next/assets/nurse_d.webp')//1024)
