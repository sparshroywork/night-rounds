import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from kit import *
import numpy as np
from PIL import Image
O=ASSETS
def den(s,step,k):
    lum=s.mean(-1);val=(lum>1e-5).astype('f4');G=[.0625,.25,.375,.25,.0625];out=np.zeros_like(s);W=np.zeros(lum.shape,'f4')
    # local mean steers the edge test, so single bright or dark texels do not protect themselves
    g=lum.copy();gw=val.copy();acc=np.zeros_like(lum);aw=np.zeros_like(lum)
    for dy in(-1,0,1):
        for dx in(-1,0,1):acc+=np.roll(g*val,(dy,dx),(0,1));aw+=np.roll(val,(dy,dx),(0,1))
    g=acc/np.maximum(aw,1e-6)
    for j,wy in enumerate(G):
        for i,wx in enumerate(G):
            d=((j-2)*step,(i-2)*step);gl=np.roll(g,d,(0,1));w=wy*wx*np.exp(-((gl-g)/(.012+k*g))**2/2)*np.roll(val,d,(0,1))
            out+=np.roll(s,d,(0,1))*w[...,None];W+=w
    return np.where((W>1e-6)[...,None]&(val>0)[...,None],out/np.maximum(W,1e-6)[...,None],s)
D=WORK
for g,sc,sz in(('A',3.,2048),('B',2.,1024)):
    a=np.load(f'{D}/lm{g}.npy').astype('f4');s=np.sqrt(np.clip(a,0,None))
    for st,k in((1,.22),(2,.14),(4,.09),(1,.10)):s=den(s,st,k)
    a=s/sc**.5;rng=np.random.default_rng(1);im=Image.fromarray(np.clip(a*255+rng.uniform(0,1,a.shape),0,255).astype('u1'))
    if im.width!=sz:im=im.resize((sz,sz),Image.BOX)
    im.save(O+f'light_{g.lower()}.webp',quality=92,method=4)
