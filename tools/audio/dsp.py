# Small sound toolkit used by make.py (numpy only; runs inside Blender's Python)
import numpy as np,subprocess,shutil,os,sys
SR=44100;FF=shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
rng=np.random.default_rng(13)
def seed(n):
    global rng;rng=np.random.default_rng(n)
def U(a,b,n=None):return rng.uniform(a,b,n)
def N(d):return int(round(d*SR))
def T(d):return np.arange(N(d))/SR
def db(x):return 10**(x/20)
def white(d):return rng.standard_normal(N(d))
def curve(n,pts):
    """gain curve over the FFT bins from (Hz, dB) points, straight lines on a log axis"""
    f=np.maximum(np.fft.rfftfreq(n,1/SR),1);p=sorted(pts);return db(np.interp(np.log(f),[np.log(max(a,1)) for a,_ in p],[b for _,b in p]))
def eq(x,pts,circ=False):
    n=x.shape[-1];m=n if circ else n+8192;return np.fft.irfft(np.fft.rfft(x,m)*curve(m,pts),m)[...,:n]
def bp(x,lo,hi,o=24,circ=False):
    """band pass; o = dB per octave outside the band"""
    P=[(hi,0),(lo,0)]
    if lo>2:P+=[(lo/2,-o),(lo/4,-2*o),(lo/16,-4*o)]
    if hi<SR/2:P+=[(hi*2,-o),(hi*4,-2*o),(hi*16,-4*o)]
    return eq(x,P,circ)
def conv(x,h):
    n=x.shape[-1]+h.shape[-1]-1;m=1<<int(np.ceil(np.log2(n)));return np.fft.irfft(np.fft.rfft(x,m)*np.fft.rfft(h,m),m)[...,:n]
def cconv(x,h):
    n=x.shape[-1];k=np.zeros(h.shape[:-1]+(n,));
    for i in range(0,h.shape[-1],n):q=h[...,i:i+n];k[...,:q.shape[-1]]+=q
    return np.fft.irfft(np.fft.rfft(x)*np.fft.rfft(k),n)
def env(d,pts,p=1):
    t=T(d);return np.interp(t,[a for a,_ in pts],[b for _,b in pts])**p
def ad(d,a,tau):
    t=T(d);return np.minimum(1,t/max(a,1e-5))*np.exp(-np.maximum(0,t-a)/tau)
def modal(fs,ts,am,d):
    """sum of ringing modes: frequencies, decay times (to 1/e), levels"""
    t=T(d);o=np.zeros(len(t))
    for f,q,a in zip(fs,ts,am):
        if f<SR*.45:o+=a*np.exp(-t/q)*np.sin(2*np.pi*f*t+U(0,.6))
    return o
def plate(f0,n,ratio,t0,tilt,d,spread=.02,hi=9000):
    """thin steel sheet: bending modes of a rectangle, higher ones die sooner"""
    m=sorted((a*a+b*b*ratio)/(1+ratio) for a in range(1,14) for b in range(1,14))[:n];f=np.array(m)*f0*(1+U(-spread,spread,n));f=f[f<hi]
    x=modal(f,t0/(1+(f/900)**.8)*U(.6,1.4,len(f)),(f/f0)**-tilt*U(.3,1,len(f)),d);return x/np.abs(x).max()
def hit(ms,d=.03,hard=1):
    """contact force: a half-sine push, plus a little grit for hard contacts"""
    x=np.zeros(N(d));k=max(2,N(ms/1000));x[:k]=np.sin(np.pi*np.arange(k)/k);x[:k*2]+=hard*.25*rng.standard_normal(k*2)*np.linspace(1,0,k*2);return x
def tap(x,m):
    """a strike on a ringing body, peak 1"""
    y=conv(x,m);y/=np.abs(y).max();c=bp(white(.03),1600,9000)*ad(.03,.0003,.0035);y[:len(c)]+=.22*c;return y/np.abs(y).max()# ring plus the dry click of contact
def put(o,x,t,g=1):
    i=N(t)
    if o.ndim==2 and x.ndim==1:x=np.stack([x,x])
    k=min(o.shape[-1]-i,x.shape[-1])
    if k>0:o[...,i:i+k]+=x[...,:k]*g
    return o
def blank(d,st=False):return np.zeros((2,N(d))) if st else np.zeros(N(d))
def stickslip(d,rate,amp,jit=.08,rough=.3):
    """friction: a train of slips. rate = [(s,Hz)], amp = [(s,0..1)]"""
    n=N(d);t=T(d);r=np.interp(t,*zip(*rate));a=np.interp(t,*zip(*amp));o=np.zeros(n+400);p=0.;w=0.
    while True:
        i=int(p)
        if i>=n:break
        w=.92*w+U(-1,1)*jit*.4;k=int(U(10,26));o[i:i+k]+=a[i]*(1+U(-rough,rough))*np.hanning(k)*np.sign(1);o[i+k//2:i+k//2+k]-=.6*a[i]*np.hanning(k)
        p+=SR/max(4,r[i]*(1+w+U(-jit,jit)))
    return o[:n]
def ir(d,rt_lo,rt_hi,first,seed_,dark=5200):
    """room response, stereo: early slaps then a tail that loses its highs first"""
    r=np.random.default_rng(seed_);n=N(d);t=np.arange(n)/SR;o=np.zeros((2,n))
    for c in(0,1):
        w=r.standard_normal(n)
        for lo,hi,k in((40,160,1.05),(160,500,1),(500,1500,.8),(1500,4000,.5),(4000,12000,.28)):
            rt=rt_hi+(rt_lo-rt_hi)*k;o[c]+=bp(w,lo,hi)*np.exp(-6.9*t/max(rt,.1))*(1-np.exp(-t/.02))*(.55 if lo<100 else 1)*(1 if hi<=4000 else .6)
        for g,tt in first:
            i=int((tt+r.uniform(-.0012,.0012))*SR);k=60;o[c,i:i+k]+=g*np.hanning(k)*9
    o=eq(o,[(60,-14),(140,0),(dark,0),(dark*2,-12)]);o*=1/np.sqrt((o**2).sum(-1).mean());return o
def wet(x,h,mix,tail=None):
    y=conv(x if x.ndim==2 else np.stack([x,x]),h);d=np.zeros_like(y);d[...,:x.shape[-1]]+=x;o=d*(1-mix*.5)+y*mix
    return o if tail is None else o[...,:N(tail)]
def fade(x,a=.002,b=.02):
    x=x.copy();i,k=max(1,N(a)),max(1,N(b));x[...,:i]*=np.linspace(0,1,i);x[...,-k:]*=np.linspace(1,0,k)**1.5;return x
def sat(x,k=1.5):return np.tanh(x*k)/np.tanh(k)
def peak(x,p=-3):return x*db(p)/max(1e-9,np.abs(x).max())
def smooth(x,s):
    """circular one-sided-ish envelope smoothing done with a gaussian window"""
    n=x.shape[-1];f=np.fft.rfftfreq(n,1/SR);return np.fft.irfft(np.fft.rfft(x)*np.exp(-(f*s*np.pi)**2/2),n)
def comp(x,th,ratio,s=.03,circ=True):
    m=(x**2).mean(0) if x.ndim==2 else x**2
    if not circ:m=np.concatenate([m,np.zeros(N(.3))])
    l=10*np.log10(np.maximum(smooth(m,s),1e-10))[:x.shape[-1]];g=np.minimum(0,(th-l)*(1-1/ratio));return x*db(g)
def limit(x,c=-1.5,s=.004):
    """peak limiter: gain dips are spread in time so nothing clips or clicks"""
    a=np.abs(x).max(0) if x.ndim==2 else np.abs(x);C=db(c);n=N(s);need=np.minimum(1,C/np.maximum(a,1e-9))
    p=np.concatenate([np.ones(n),need,np.ones(n)]);w=np.lib.stride_tricks.sliding_window_view(p,2*n+1).min(-1);k=np.hanning(n+2)[1:-1];k/=k.sum()
    g=np.convolve(np.concatenate([np.full(n//2,w[0]),w,np.full(n,w[-1])]),k,'valid')[:len(w)];return np.clip(x*g,-C,C)
def loud(x):
    """BS.1770 loudness, gated, good enough for short clips too"""
    y=np.atleast_2d(eq(x,[(20,-20),(38,-6),(80,-1),(150,0),(1000,0),(2000,2.5),(4000,4),(16000,4)]));b,h=N(.2),N(.05);n=max(1,(y.shape[-1]-b)//h+1);e=np.array([(y[:,i*h:i*h+b]**2).mean(-1).sum() for i in range(n)])+1e-12
    l=-.691+10*np.log10(e);k=l>-70
    if not k.any():return -70.
    r=-.691+10*np.log10(e[k].mean())-10;k&=l>r;return float(-.691+10*np.log10(e[k].mean()))
def level(x,lufs,c=-1.5):
    for _ in range(4):x=limit(x*db(lufs-loud(x)),c)
    return x
def load(f,af='',ch=1):
    a=[FF,'-v','error','-i',f]+(['-af',af] if af else [])+['-f','f32le','-ac',str(ch),'-ar',str(SR),'-'];r=np.frombuffer(subprocess.run(a,capture_output=True,check=True).stdout,'<f4').astype('f8');return r if ch==1 else r.reshape(-1,ch).T
def save(x,f,k=64,sr=SR):
    y=np.atleast_2d(x);c=y.shape[0];os.makedirs(os.path.dirname(f),exist_ok=True)
    subprocess.run([FF,'-v','error','-y','-f','f32le','-ar',str(SR),'-ac',str(c),'-i','-','-ar',str(sr),'-c:a','libmp3lame','-b:a',f'{k}k','-compression_level','0','-map_metadata','-1',f],input=y.T.astype('<f4').tobytes(),check=True)
