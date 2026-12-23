"""blender -b --factory-startup -P agnes_tex.py: nurse_d.webp (richer skin, eyes, stains) and nurse_m.webp (R roughness, G cloth, B skin)."""
import bpy,os,numpy as np
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
im=bpy.data.images.load(os.path.abspath(R+'/next/assets/nurse_d.webp')); W,H=im.size
a=np.empty(W*H*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(H,W,4)[::-1].copy()
rgb=a[...,:3]; al=a[...,3]
Y,X=np.mgrid[0:H,0:W].astype(np.float32); X=(X+.5)/W; Y=(Y+.5)/H
rng=np.random.default_rng(7)
def noise(f,s=0):
    g=np.random.default_rng(s+f).random((f+1,f+1)).astype(np.float32); x=X*f; y=Y*f; i=x.astype(int).clip(0,f-1); k=y.astype(int).clip(0,f-1)
    u=x-i; v=y-k; u=u*u*(3-2*u); v=v*v*(3-2*v)
    return (g[k,i]*(1-u)+g[k,i+1]*u)*(1-v)+(g[k+1,i]*(1-u)+g[k+1,i+1]*u)*v
def fbm(f,o=4,s=0): return sum(noise(f*2**i,s+i*31)*.5**i for i in range(o))/sum(.5**i for i in range(o))
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
rect=lambda x0,y0,x1,y1:(X>=x0)&(X<=x1)&(Y>=y0)&(Y<=y1)
r,g,b=rgb[...,0],rgb[...,1],rgb[...,2]; lum=rgb.mean(-1)
navy=ss(.0,.03,b-r)
eye=rect(.886,.568,1,.69); hair=rect(.638,.68,1,1)|rect(.688,.518,.852,.672); shoe=rect(.552,.598,.712,.75)|rect(.485,.91,.66,.99); badge=rect(.58,.455,.665,.585); bag=rect(.432,.72,.565,.9)
cloth=((X<.303)&((X<.262)|(Y<.5)|(Y>.86))|((X<.422)&(Y<.5))).astype(np.float32); cloth=np.where((X>=.42)&(Y<.515)&~badge,ss(.3,.7,navy)*(1-((X>.42)&(X<.57)&(Y>.4)|(X>.845)&(Y>.4))),cloth)
neckcloth=((X>.6)&(X<.83)&(Y>.262)&(Y<.32)&(g>r*1.0)&(lum>.3)); 
oth=eye|hair|shoe|badge|bag
skin=(1-np.clip(cloth,0,1))*(~oth)*ss(.12,.2,lum+.1*(rect(.6,.07,.83,.3)))
apron=cloth*ss(.0,.04,r-b)*ss(.12,.25,lum)
# skin: cold, thin, veined
v=1-np.abs(fbm(14,4,3)-.5)*9; vein=np.clip(v,0,1)**2*ss(.45,.7,fbm(5,2,9)); v2=np.clip(1-np.abs(fbm(26,3,17)-.5)*10,0,1)**2*ss(.5,.7,fbm(7,2,5))
mott=fbm(18,4,21)-.5; pores=noise(1024,77)-.5
s=rgb.copy()
m=lum[...,None]; s=m+(s-m)*.85; s=s*(1+.32*mott[...,None])*(1+.10*pores[...,None])
s=s*(1-.30*vein[...,None]*np.array([1,.75,.55]))*(1-.22*v2[...,None]*np.array([.6,1,.9]))
# sockets, lips, cheeks of the face island (centres in uv)
def blob(cx,cy,rx,ry,p=1): return np.exp(-(((X-cx)/rx)**2+((Y-cy)/ry)**2)*p)
sock=blob(.672,.177,.034,.03)+blob(.743,.177,.034,.03); s=s*(1-.5*np.clip(sock,0,1)[...,None]*np.array([.8,1,.95]))
rimr=blob(.672,.178,.016,.011)+blob(.743,.178,.016,.011); s=s*(1-np.clip(rimr,0,1)[...,None]*.45*np.array([.15,1,1]))
cheek=blob(.655,.222,.018,.03)+blob(.76,.222,.018,.03); s=s*(1-.33*np.clip(cheek,0,1)[...,None])
lip=blob(.708,.218,.014,.011); crack=np.clip(1-np.abs(noise(300,5)-.5)*8,0,1)
s=s*(1-np.clip(lip,0,1)[...,None]*(.35+.4*crack[...,None])*np.array([.75,1,1]))
drip=np.clip(blob(.703,.243,.0035,.022)+blob(.7145,.236,.003,.014)+blob(.668,.215,.003,.028)+blob(.747,.21,.0028,.022),0,1)*ss(.3,.6,noise(200,8)+.25)
s=s*(1-drip[...,None]*.75*np.array([.6,.97,1]))
# apron and dress
st=ss(.56,.66,fbm(9,5,41)); st2=ss(.62,.70,fbm(16,5,52)); hem=ss(.26,.36,np.where(Y<.5,Y,Y-.515))
c=rgb*(1+.35*(fbm(30,4,61)-.5)[...,None])
c=c*(1-apron[...,None]*(.45*st[...,None]*np.array([.55,.78,.92])+.62*st2[...,None]*np.array([.75,.97,1])))
c=c*(1-(apron*hem*.35)[...,None])
c=c*(1-.25*navy*cloth*(fbm(40,3,71)>.5))[...,None]
out=rgb*(1-skin[...,None])+s*skin[...,None]; cm=np.clip(cloth,0,1)[...,None]*(1-skin[...,None]); out=out*(1-cm)+c*cm
# eye: clouded iris, pin pupil, bloodshot white
d=np.hypot(X-.9455,Y-.628); an=np.arctan2(Y-.628,X-.9455)
fib=.5+.5*np.sin(an*47+6*noise(60,3)); iris=np.stack([.50+.16*fib,.53+.15*fib,.50+.12*fib],-1)*(.62+.38*ss(.020,.010,d))[...,None]
wh=np.array([.66,.60,.52])*(1-.25*ss(.03,.055,d))[...,None]
vs=np.clip(1-np.abs(np.sin(an*13+9*fbm(24,4,91)))*5,0,1)*ss(.021,.036,d); wh=wh*(1-vs[...,None]*.75*np.array([.2,1,1]))
e=wh+(iris-wh)*ss(.0215,.0195,d)[...,None]; e=e*(1-.7*np.exp(-((d-.0205)/.0022)**2)[...,None]); e=e*(1-ss(.0062,.0050,d)[...,None]*.97)
out=np.where((eye&(d<.056))[...,None],e,out)
out=np.where(hair[...,None],out*np.array([.60,.60,.60]),out)
out=np.where(bag[...,None],out*np.array([.30,.07,.05]),out)
rough=np.full((H,W),.7,np.float32)
rough=rough+(.90-.10*st-.28*st2*apron-rough)*np.clip(cloth,0,1)
oil=np.clip(blob(.708,.13,.05,.03)+blob(.708,.19,.012,.03)+blob(.708,.235,.02,.012),0,1)
rough=rough+((.60+.25*mott+.10*pores-.16*oil-.22*np.clip(rimr+lip+drip,0,1))-rough)*skin
rough=np.where(eye,.09,rough); rough=np.where(hair,.6,rough); rough=np.where(shoe,.42+.3*fbm(30,3,99),rough); rough=np.where(bag,.25,rough); rough=np.where(badge,.3,rough)
def save(px,name,q,sz=None):
    o=bpy.data.images.new(name,W,H,alpha=True); f=np.ones((H,W,4),np.float32); f[...,:px.shape[-1]]=np.clip(px,0,1); f=f[::-1]; o.pixels.foreach_set(f.ravel()); 
    if sz:o.scale(sz,sz)
    t='tools/blender/work/agnes_'+name+'.png'; o.filepath_raw=t; o.file_format='PNG'; o.save(); os.system(f'cwebp -quiet -q {q} -exact "{t}" -o "{os.path.abspath(R)}/assets/hd/{name}.webp"')
save(np.concatenate([out,al[...,None]],-1),'nurse_d',86)
save(np.stack([rough,np.clip(cloth,0,1),skin],-1),'nurse_m',82,1024)
