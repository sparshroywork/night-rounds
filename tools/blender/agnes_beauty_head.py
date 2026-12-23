"""The calm face Sister Agnes shows on the title page: shape only. Everything is a formula in millimetres, measured from the middle of
the eye line: x to her left, z up, f ahead of the glabella. surf(th,z) gives the skin for an angle round the head and a height."""
import numpy as np
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
mix=lambda a,b,k:a+(b-a)*k
smax=lambda a,b,k:np.maximum(a,b)+k*np.log1p(np.exp(-np.abs(a-b)/k))
smin=lambda a,b,k:-smax(-a,-b,k)
G=lambda d,s:np.exp(-(np.asarray(d,float)/s)**2)
def mono(t):                                                  # smooth curve through (x,y) pairs
    t=np.array(sorted(t),float);X,Y=t.T;h=np.diff(X);d=np.diff(Y)/h;m=np.zeros(len(X));m[0],m[-1]=d[0],d[-1]
    for i in range(1,len(X)-1):m[i]=0 if d[i-1]*d[i]<=0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i])
    def f(x):
        x=np.clip(np.asarray(x,float),X[0],X[-1]);i=np.clip(np.searchsorted(X,x)-1,0,len(X)-2);u=(x-X[i])/h[i]
        return Y[i]*(1+2*u)*(1-u)**2+h[i]*m[i]*u*(1-u)**2+Y[i+1]*u*u*(3-2*u)+h[i]*m[i+1]*u*u*(u-1)
    return f
AXF=-115.                                                     # the axis the face is unrolled round (y=-.090 in the model)
EYE=np.array([31.,-26.6,0.]);ER=17.8;THM=np.radians(118)
# ---- broad form, without nose, lips and lids: at each height, points (x,f)
SEC={ 92:[(0,-27),(22,-31),(42,-46),(55,-72),(61,-108)],
 68:[(0,-8.6),(20,-11.),(39,-22.5),(53,-42),(62,-71),(67,-107),(66,-140)],
 45:[(0,-1.2),(20,-3.2),(38,-11.6),(49,-25),(57,-45),(63,-75),(67.5,-107),(67,-140)],
 22:[(0,-.7),(12,-1.),(25,-2.),(37,-6.),(46.5,-14.),(53,-26),(58,-43),(63.5,-72),(67.5,-105),(67,-140)],
 6:[(0,-9),(13,-12.),(22,-13.),(31,-12.2),(40,-14.4),(48,-20.8),(55,-32),(60.5,-47),(65.5,-74),(68,-104),(67,-138)],
 -9:[(0,-6),(13,-10.4),(22,-11.6),(31,-11.2),(41,-12.8),(50,-19),(58,-32),(63.,-48),(66.5,-72),(68,-102),(66,-135)],
 -22:[(0,-2.5),(13,-6.),(24,-6.8),(34,-8.2),(44,-13.),(52.5,-22.5),(59.5,-37),(63.5,-55),(65.5,-78),(66,-102)],
 -40:[(0,1.8),(12,.4),(22,-3.6),(31,-9.4),(40,-17.4),(47.5,-28),(53.5,-42),(58.,-59),(61,-80),(63,-104)],
 -58:[(0,4.),(12,1.6),(21,-4.),(28.5,-10.),(35.5,-18.),(42.5,-29.5),(48,-43),(52.,-60),(55.5,-80),(59,-104)],
 -76:[(0,.2),(9.5,-1.8),(17.5,-7.4),(25,-15.),(31.5,-24.),(38,-36),(43.5,-51),(48,-69),(51.5,-90)],
 -89:[(0,1.8),(7,.2),(13.5,-5.4),(20,-14.),(26.5,-25),(33.5,-39),(39,-55),(44.5,-74)],
 -99:[(0,-2.),(7,-4.2),(13,-10.6),(19.5,-20.6),(26,-33.),(32,-49)]}
# a slim oval: how much the sides draw in at each height (cheekbone kept, jaw tapering to a small chin)
SLIM=mono([(92,.93),(68,.93),(45,.935),(22,.94),(6,.93),(-9,.915),(-22,.91),(-40,.90),(-58,.865),(-76,.82),(-89,.82),(-99,.86)])
SEC={z:[(x*mix(1.,float(SLIM(z)),float(ss(6 if z<-70 else 22,46 if z>-50 else 30,x))),f) for x,f in l] for z,l in SEC.items()}
def _tps():
    P=[]
    for z,l in SEC.items():
        for x,f in l:
            for s in((1,-1) if x else (1,)):th=np.arctan2(s*x,f-AXF);P.append((th*92,z,np.hypot(x,f-AXF)))
    P=np.array(P);n=len(P);d=np.hypot(P[:,None,0]-P[None,:,0],P[:,None,1]-P[None,:,1]);K=d*d*np.log(d+1e-9)+np.eye(n)*14.
    A=np.zeros((n+3,n+3));A[:n,:n]=K;A[:n,n]=A[n,:n]=1;A[:n,n+1:]=P[:,:2];A[n+1:,:n]=P[:,:2].T
    return P,np.linalg.solve(A,np.r_[P[:,2],0,0,0])
_P,_W=_tps()
def broad(th,z):
    sh=np.shape(th);a=np.ravel(th)*92;b=np.ravel(z);o=np.empty(len(a))
    for i in range(0,len(a),20000):
        d=np.hypot(a[i:i+20000,None]-_P[None,:,0],b[i:i+20000,None]-_P[None,:,1]);o[i:i+20000]=(d*d*np.log(d+1e-9))@_W[:-3]+_W[-3]+_W[-2]*a[i:i+20000]+_W[-1]*b[i:i+20000]
    return o.reshape(sh)
# ---- lines the painter needs too
XI,XO,ZI,ZO=15.4,46.4,-1.6,1.9 # corners of the eye
_eu=lambda u:np.clip(u,1e-6,1-1e-6)
def _bell(u,a,b):u=_eu(u);p=a/(a+b);return u**a*(1-u)**b/(p**a*(1-p)**b)
def lidline(x,blink=0.):                                      # heights of upper and lower lid edge at |x|
    u=(np.abs(x)-XI)/(XO-XI);b=mix(ZI,ZO,np.clip(u,0,1))
    lo=b-5.7*_bell(u,.98,.70)-.5*G(u-.08,.07);up=b+7.5*_bell(u,.68,.66)
    return mix(up,lo+.25,blink),lo
MWX=24.2
zmouth=mono([(0,-61.7),(3,-61.5),(7.5,-60.9),(13,-60.8),(19,-59.6),(MWX,-57.6),(33,-55.5)])
zlipu=mono([(0,-54.2),(1.8,-53.8),(4.8,-52.9),(8.5,-53.6),(13.5,-55.0),(19.5,-56.8),(MWX,-57.6),(33,-55.5)])
zlipl=mono([(0,-71.6),(5,-71.3),(11,-69.4),(17,-65.2),(21.5,-60.8),(MWX,-57.6),(33,-55.5)])
_prof=mono([(26,-.8),(20,-1.),(12,-3.3),(6,-4.3),(1,-3.4),(-6,.3),(-14,5.4),(-21,10.),(-27,13.8),(-31,15.4),(-34.5,14.0),(-37,12.),(-39,7.8),(-41,4.6),(-44,2.8)])
_wid=mono([(26,10),(16,7.4),(6,5.2),(-6,5.1),(-18,5.4),(-26,5.8),(-32,5.5),(-36,3.9),(-40,3.2),(-46,5)])
def creaseline(x):                                            # fold of the upper lid
    u=(np.abs(x)-XI)/(XO-XI);return lidline(x)[0]*0+mix(ZI,ZO,np.clip(u,0,1))+2.3+7.6*_bell(np.clip(mix(.03,.97,u),.001,.999),.50,.42)-1.0*np.clip(u-.75,0,1)
def surf(th,z,blink=0.):
    th=np.asarray(th,float);z=np.asarray(z,float);R=broad(th,z);x=R*np.sin(th);f=AXF+R*np.cos(th);X=np.abs(x);cz=np.maximum(np.cos(th),.35)
    d=np.zeros_like(R)                                        # added ahead (f), only where the face looks forward
    # soft modelling of cheek, chin, brow
    d+=1.3*G(X-38,15)*G(z+20,12)                              # apple of the cheek and cheekbone
    d-=.5*G(X-41,12)*G(z+47,14)                              # a light hollow under it
    d+=.9*G(X,9)*G(z+90,8)-.9*G(X,14)*G(z+77,4.2)             # chin and the dip under the lip
    d+=.5*G(X-32,13)*G(z-19,6)-.5*G(X,7)*G(z-12,8)            # brow bone, open between the brows
    d-=.7*G(X-15,5)*G(z-5,8)                                 # inner corner, beside the bridge
    d-=.5*G(X-20-.38*(-z-32),3.4)*ss(-28,-38,z)*ss(-60,-50,z) # hint of the fold from nose to mouth
    b=f+d
    # nose
    front=X<30
    bm=np.interp(z,[-46,-40,-22,-9,6,22,30],[2.6,1.6,-2.5,-6,-9,-.8,-1]);p=_prof(z);w=_wid(z);on=ss(27,20,z)*ss(-46,-42,z)
    dor=bm-9+(p-bm+9)*np.exp(-(X/(w*1.36))**2.0)-60*ss(20,30,X)
    q=np.maximum(0,7.5**2-X**2*1.02-((z+30.6)*1.0)**2);tip=7.3+np.sqrt(q);tip=np.where(q>0,tip,-40)
    a1=(X-8.6)/4.7;a2=(z+33.2+.25*(X-8.6))/6.0;q=1-a1*a1-a2*a2;ala=np.where(q>0,-3.4+8.6*np.sqrt(np.maximum(q,0))-.42*(X-8.6),-40)
    n=smax(dor,tip,2.6);n=smax(n,ala,2.4);nose=np.where(front,smax(b,n,1.0),b);f2=mix(b,nose,on*front)
    no=G((X-5.7+.28*(z+38.2))/2.7,1)*G((z+38.3-.18*(X-5.7))/1.7,1);f2=f2-3.6*no*on             # nostrils
    # lips
    zm,zu,zl=zmouth(X),zlipu(X),zlipl(X);inx=ss(MWX+1.2,MWX-3.2,X);tu=np.clip((zu-z)/np.maximum(zu-zm,.25),0,1);tl=np.clip((z-zl)/np.maximum(zm-zl,.25),0,1)
    up=z>zm;au=4.2*(1-.55*(X/MWX)**2);al=4.6*(1-.60*(X/MWX)**2.2)+.35*G(X-6,4)
    lip=np.where(up,au*np.sin(np.pi*np.clip(tu,0,1)**.95*.80)**.85,al*np.sin(np.pi*np.clip(tl,0,1)**.80*.84)**.80)*((z<=zu)&(z>=zl))
    # the lips stand on a soft swell so their edges never cut
    f2=f2+inx*lip+.8*G((z+62)/12,1)*G(X/20,1)+.14*G(z-zu-.5,1.2)*inx*ss(25,17,X)
    f2-=1.6*G(z-zm,1.2)*ss(MWX+2.8,MWX-4,X)+.45*G(X-MWX-.6,2.6)*G(z+57.6,2.6)                    # line between them, and the tucked corners
    f2+=.55*G(X-mix(4.6,3.4,ss(-52,-42,z)),1.7)*ss(-54.5,-50,z)*ss(-40.5,-46,z)-.5*G(X,2.4)*ss(-55,-50.5,z)*ss(-40,-46,z)   # philtrum
    # lids lie on the ball
    dx=X-EYE[0];rr=np.hypot(dx,z);lu,ll=lidline(X,blink);uu=(X-XI)/(XO-XI)
    q=np.maximum(0,(ER+1.35)**2-dx*dx-z*z);ball=np.where(q>0,EYE[1]+np.sqrt(q),-60)
    cr=creaseline(X);inn=ss(-.12,.10,uu)*ss(1.14,.93,uu)
    s=np.where(front|(X<52),smax(f2,ball,1.0),f2);k=ss(20,14.5,rr);f3=mix(f2,s,k)
    near=ss(22,16.5,rr);lo_=ss(ll-6,ll-1,z)
    clos=ss(3.6,.0,np.maximum(np.maximum(z-lu,ll-z),0)+.9*np.maximum(np.maximum(X-XO,XI-X),0));f3=mix(f3,np.where(q>0,ball,f3),clos*near)
    f3-=(1.15*G(z-cr,.85)*inn*(1-.85*blink))                     # crease
    f3+=(1.0*G(z-cr-2.8,2.5)*ss(-.05,.4,uu)*ss(1.25,.8,uu)-.5*G(z-(lu+cr)/2,2)*0)*(1-.5*blink)      # the soft fold above it
    f3+=.42*G(z-ll+1.9,1.25)*inn                                 # little roll under the eye
    f3-=.45*G(z-(ll-6.8+.05*dx),1.8)*ss(-.25,.1,uu)*ss(.95,.5,uu)
    R2=np.hypot(x,f3-AXF);R2=np.where(X<56,mix(R2,R,ss(50,56,X)),R)
    th2=np.where(X<56,mix(np.arctan2(x,f3-AXF),th,ss(50,56,X)),th)
    # under the jaw into the neck
    A=np.degrees(np.abs(th));zj=np.interp(A,[0,12,25,40,54,66,78,95,130],[-103,-102,-97,-86,-73,-58,-36,-20,-16]);zj=zj+0*z
    Zn=np.interp(A,[0,20,40,60,80,130],[15.5,15,14,13,12,12])
    rn=np.interp(A,[0,20,40,60,90,130],[53,49,43,39.5,40,48])+np.interp(z,[-175,-150,-125,-110],[9,3.5,0,0])+1.0*G(A-0,14)*G(z+128,8)
    k=ss(zj+1.5,zj-Zn,z);k=k**.8;Rb=np.minimum(R2,mix(R2,np.maximum(R2,60),0));RJ=broad(th,np.maximum(z,zj-2));Rq=np.where(z<zj-2,np.minimum(RJ,R2+99),R2);Rf=mix(Rq,rn,k)
    return Rf*np.sin(th2),AXF+Rf*np.cos(th2),z
def squat(z):z=np.asarray(z,float);t=np.clip((-54-z)/46,0,None);return z+6.5*np.where(t<1,t*t*(3-2*t),1.)      # a shorter lower face: from the lips down it closes up
def m3(p):x,f,z=p;return np.stack([x/1e3,-(.205+f/1e3),1.4862+squat(z)/1e3],-1)      # to the model's own space in Blender: metres, -y ahead
def normal(th,z,e=.12,**k):
    a=m3(surf(th+e/100,z,**k))-m3(surf(th-e/100,z,**k));b=m3(surf(th,z+e,**k))-m3(surf(th,z-e,**k));n=np.cross(a,b);return n/np.maximum(np.linalg.norm(n,axis=-1),1e-12)[...,None]
