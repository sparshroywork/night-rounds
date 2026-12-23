# Feet, hearts, breath and Sister Agnes's voice. Used by make.py.
# Her voice and laughs are made only from the recordings in assets/voice and assets/audio.
import numpy as np,glob,os,json,dsp,words
from dsp import *
V={}
def src(n):
    if n not in V:V[n]=load(ROOT+'assets/'+('audio/' if n.startswith(('laugh','step')) else 'voice/')+n+'.mp3','afftdn=nr=10:nf=-52' if not n.startswith('step') else '')
    return V[n]
def norm(x):return x/max(1e-9,np.abs(x).max())
# ---------- feet ----------
def body(bands,d):
    """what a struck floor does: every band of noise dies at its own speed (dense, damped, no clear pitch)"""
    o=np.zeros(N(d));t=T(d)
    for lo,hi,tau,g in bands:n=bp(white(d),lo,hi,18);o+=g*n/n.std()*np.exp(-t/(tau*U(.85,1.15)))
    return o
def strike(ms,bands,d=.3,bounce=.35,gap=.007):
    f=np.zeros(N(.03));k=max(3,N(ms/1000));f[:k]=np.sin(np.pi*(np.arange(k)+.5)/k)**1.3;i=N(gap*U(.8,1.3));f[i:i+k]+=bounce*U(.6,1.2)*np.sin(np.pi*(np.arange(k)+.5)/k);return norm(conv(f,body(bands,d)))[:N(d)]
def knock(ms,bands,hard,split=380,**k):
    """soft weight of the foot plus the quick hard edge of the heel, landing together"""
    return norm(strike(ms,[b for b in bands if b[0]<split],**k)+hard*strike(.45,[b for b in bands if b[1]>split],**k))
def grit(d,n,lo=900,hi=6000):
    """sand and dust under a sole: many tiny contacts of very unequal size"""
    x=np.zeros(N(d))
    for t in dsp.rng.beta(1.6,2.4,n)*d*.92:x[min(len(x)-1,int(t*SR))]+=U(-1,1)*U(0,1)**3
    return norm(bp(x,lo,hi,12))
def scuff(d):
    s=src('step%d'%int(U(1,7)));r=U(.8,1.2);s=np.interp(np.arange(int(len(s)/r))*r,np.arange(len(s)),s);s=bp(s,500,6500,12);k=min(len(s),N(d));s=s[:k];return norm(comp(norm(s),-20,3,.01,False))*np.hanning(k)**.5
SHOE=((55,110,.030,.55),(110,220,.026,1),(220,420,.018,.8),(420,900,.012,.8),(900,2000,.008,.6),(2000,5000,.005,.34),(5000,10000,.003,.04))
HEEL=((110,260,.020,.12),(260,650,.017,.26),(650,1400,.016,.36),(1400,2600,.019,1),(2600,4800,.016,1.15),(4800,9000,.008,.5))
def crisp(make,s0):
    """keep only takes whose loudest moment is in the first few milliseconds, as in a real footfall"""
    for k in range(60):
        x=make(s0+1000*k);e=np.abs(x)
        if e[:N(.008)].max()>=.97*e.max():break
    return x
def shoe(run,i):return crisp(lambda s:shoe_(run,i,s),1100+i+50*run)
def heel(fast,i):return crisp(lambda s:heel_(fast,i,s),1200+i+50*fast)
def shoe_(run,i,s_):
    dsp.seed(s_);L=i%2;o=blank(.55);q=1 if L else .93;S=[(a*q,b*q,t,g) for a,b,t,g in SHOE]
    put(o,knock(1.6 if run else 2.0,S,.95 if run else .8),.004,1)
    g=(U(.045,.065) if run else U(.105,.15))+(.008 if L else 0);soft=[(a,b,t*1.15,g_*(1 if a<900 else .55)) for a,b,t,g_ in S];put(o,knock(3.5,soft,.40,bounce=.6,gap=.013),g,U(.5,.65) if run else U(.26,.40))
    put(o,grit(g+.09,70 if run else 45),.012,U(.07,.12)*(1.5 if run else 1));put(o,scuff(.2),g-.02,U(.08,.15)*(1.4 if run else 1))
    if not run:put(o,scuff(.14),g+.12,U(.02,.05))# the sole peels off
    return eq(o,[(40,-14),(75,0),(6000,0),(11000,-8),(16000,-20)])
def heel_(fast,i,s_):
    dsp.seed(s_);L=i%2;q=1 if L else 1.06;o=blank(.6);B=[(a*q,min(b*q,16000),t,g*U(.8,1.2)) for a,b,t,g in HEEL];c=strike(.22,B,.3,.22,.0035)
    m=modal(np.array([1650,2280,2950,3700,4600])*q*(1+U(-.05,.05,5)),[.011,.010,.009,.007,.005],U(.5,1,5),.08);c[:len(m)]+=.30*m/np.abs(m).max();put(o,norm(c),.004,1)
    put(o,strike(2.4,((80,160,.03,.8),(160,320,.022,1)),.2),.004,.30)# her weight
    g=U(.050,.066) if fast else U(.082,.118);T2=[(a*.8,b*.8,t*.8,g_*(1 if a<2600 else .5)) for a,b,t,g_ in B];put(o,strike(.5,T2,.2,.3,.005),g,U(.24,.36));put(o,grit(.05,14,1500,7000),g,U(.03,.07))
    return wet(o,WARD,.07,.6).mean(0)
# ---------- heart: S1 and S2 are separate files, so the gap can follow the rate ----------
def heart(which,i):
    dsp.seed(1300+i+20*which);d=.34;t=T(d);o=np.zeros(len(t));parts=((.030,34,.040,1),(.052,52,.030,.7),(.044,88,.022,.42)) if not which else ((.022,48,.026,.8),(.036,74,.020,.8),(.030,115,.015,.4))
    for c,f,w,g in parts:
        c*=U(.92,1.08);e=np.where(t<c,np.exp(-((t-c)/(w*.55))**2),np.exp(-(t-c)/w));n=bp(white(d),f*.75,f*1.3,30);o+=g*e*(np.cos(2*np.pi*f*U(.95,1.05)*(t-c)+U(-.6,.6))+.45*n/n.std())
    k=.036 if not which else .026;e=np.where(t<k,np.exp(-((t-k)/.013)**2),np.exp(-(t-k)/(.026 if not which else .018)));n=bp(white(d),150,360,20);o=norm(o)+.36*e*n/n.std()# valve and chest wall, the part small speakers can play
    return norm(eq(o,[(18,-20),(28,0),(120,0),(400,-7),(700,-24),(1500,-50)]))
# ---------- voice tools ----------
def res(x,r):n=int(len(x)/r);return np.interp(np.arange(n)*r,np.arange(len(x)),x)
def wsola(x,n):
    """change length to n samples, pitch kept"""
    F,Hh,S=1764,882,400;w=np.hanning(F+1)[:F];x=np.concatenate([np.zeros(S+F),x,np.zeros(S+3*F)]);L=len(x)-2*S-4*F;o=np.zeros(n+3*F);r=L/n;p=S+F
    for k in range(0,n+Hh,Hh):
        a=max(S,min(S+F+int(k*r)-F//2,len(x)-2*F-S-1))
        if k:t=x[p+Hh:p+Hh+F];z=x[a-S:a+S+F];c=np.correlate(z,t,'valid');e=np.sqrt(np.convolve(z**2,np.ones(F),'valid')+1e-9);a=a-S+int((c/e).argmax())
        o[k:k+F]+=x[a:a+F]*w;p=a
    return o[Hh:Hh+n]
def shift(x,r,n=None):return wsola(res(x,r),n or len(x))
def frames(x,F=1024,h=256):
    p=np.concatenate([np.zeros(F),x,np.zeros(2*F)]);k=(len(p)-F)//h;return np.lib.stride_tricks.sliding_window_view(p,F)[::h][:k]*np.hanning(F),k
def envel(M,q=34):
    c=np.fft.irfft(np.log(M+1e-7),axis=-1);n=c.shape[-1];w=np.zeros(n);w[:q]=2;w[0]=1;return np.exp(np.fft.rfft(c*w,axis=-1).real)
def ola(S,n,F=1024,h=256):
    y=np.fft.irfft(S,axis=-1)*np.hanning(F);o=np.zeros(F*4+n+h*len(y))
    for i in range(len(y)):o[i*h:i*h+F]+=y[i]
    return o[F:F+n]/1.5
def whisper(x,warp=1.0):
    """the same mouth shapes, with breath in place of the vocal cords"""
    f,k=frames(x);E=envel(np.abs(np.fft.rfft(f)));b=np.arange(513)
    if warp!=1:E=np.array([np.interp(b/warp,b,e) for e in E])
    z=np.fft.rfft(frames(dsp.rng.standard_normal(len(x)))[0][:k]);o=ola(E*z,len(x));o=eq(o,[(120,-30),(400,-9),(900,-2),(1800,0),(5000,-3),(9000,-9)]);return o*(np.sqrt((x**2).mean())/(o.std()+1e-9))
def rasp(x,depth=.6,lo=34,hi=62):
    """false cords: uneven slow flutter over the voice, never a steady rate"""
    n=len(x);g=np.zeros(n+6000);p=0;r=U(lo,hi)
    while p<n:r=np.clip(r+U(-7,7),lo,hi);k=int(SR/r*U(.72,1.3));g[p:p+k]=U(.35,1)*np.sin(np.pi*np.linspace(0,1,k)**.55)**1.5;p+=k
    m=1-depth+depth*1.7*g[:n];y=x*m;return y+.5*depth*bp(np.tanh(6*norm(y))*np.abs(y).max(),900,5200,12)*(.6+.4*m)*np.clip(np.abs(smooth(np.abs(x),.03))/(np.abs(x).max()*.25+1e-9),0,1)
def f0s(x,hop=441):
    o=[];F=1764;e=np.sqrt((x**2).mean())
    for i in range(0,max(1,len(x)-F),hop):
        w=x[i:i+F]*np.hanning(F);a=np.fft.irfft(np.abs(np.fft.rfft(w,4096))**2);lo,hi=int(SR/1000),int(SR/90);k=lo+int((a[lo:hi]*np.linspace(1,.85,hi-lo)).argmax());o.append(SR/k if a[k]>.5*a[0] and w.std()>.15*e else 0)
    return np.array(o)
def grains(x):
    p=f0s(x);o=[];i=1200
    while i<len(x)-1200:
        f=p[min(len(p)-1,i//441)]
        if not f:i+=300;continue
        k=int(SR/f);s=x[i-k//2:i+k//2+1];i+=int(np.abs(s).argmax())-k//2
        if i-k<0 or i+k+1>len(x):break
        o.append((x[i-k:i+k+1]*np.hanning(2*k+1),k));i+=k
    return o
def sing(g,f,amp,wand=.35):
    """replay the pitch periods of a real voice at new times: her timbre, any melody. f, amp = per-sample curves"""
    g=[(x/(x.std()+1e-9)*.1,k) for x,k in g];n=len(f);o=np.zeros(n+6000);p=1200.;j=len(g)*.3
    while p<n:
        fr=max(60,f[int(p)]);j=np.clip(j+U(-1,1)*wand*len(g)**.5,0,len(g)-1);x,k=g[int(j)];k2=min(k,1100);x=x[k-k2:k+k2+1];o[int(p)-k2:int(p)+k2+1]+=x*amp[int(p)]*(1+U(-.07,.07));p+=SR/fr*(1+U(-.006,.006))
    return o[:n]
def cut(n,a,b):return fade(src(n)[N(a):N(b)],.006,.03)
def ghost(x,pre=.38):
    """her own echo played backwards leads into the line"""
    k=N(pre+.06);y=conv(x[:N(.5)][::-1],WARD[0])[:k][::-1]*np.linspace(0,1,k)**2;o=np.zeros(N(pre)+len(x));o[N(pre):]+=x;o[:k]+=y/(y.std()+1e-9)*x.std()*.22;return o
def creature(x,dark=.88,low=.30,air=.30,r=.35):
    """keep the words in front; add a deeper throat behind them, breath on top and an uneven rasp"""
    x=x*db(-20-loud(x));a=shift(x,dark);b=rasp(shift(x,dark*.62),.85,24,44);w=whisper(x,.94);a=(1-r)*a+r*rasp(a,.7);o=a+low*b+air*w*.8;return eq(o,[(70,-24),(120,-2),(240,1.5),(500,-1),(1200,0),(2800,2.5),(5200,1),(9000,1),(15000,-6)])
def done(x,l=-16,room=.10):
    x=x*db(-20-loud(x));x=comp(x,-20,2.4,.05,False);y=conv(np.stack([x,x]),WARD).mean(0);o=np.concatenate([x,np.zeros(N(.35))]);o+=room*y[:len(o)]
    return fade(level(o,l,-1.5),.004,.12)
def crackle(d,rate):
    """wet throat: little bubbles that rise in pitch as they burst"""
    o=blank(d+.1)
    for _ in range(int(rate*d)):q=U(.006,.022);u=T(q);f=U(280,900);put(o,np.sin(2*np.pi*np.cumsum(f*(1+U(.4,1.6)*u/q))/SR)*np.sin(np.pi*u/q)**.6*np.exp(-u/q*2),dsp.rng.beta(2,2)*d,U(.1,1)**2)
    return o[:N(d)]
def breath(d,inn,wetness,warp,seed_):
    """air through a real mouth shape taken from her recordings"""
    dsp.seed(seed_);a,b=(cut('stun0',.1,.8),cut('stun2',.1,.9));Ea,Eb=[np.median(envel(np.abs(np.fft.rfft(frames(q)[0][8:-12]))),0) for q in(a,b)];z=white(d);f,k=frames(z);t=np.linspace(0,1,k)[:,None];bi=np.arange(513)
    w=warp*(1.18 if inn else 1);Ea,Eb=[np.interp(bi/w,bi,e/e.max()) for e in(Ea,Eb)];m=(t if inn else 1-t);E=(Ea*m+Eb*(1-m))**.8;x=ola(np.fft.rfft(f)*E,len(z));p=U(.55,.75) if inn else U(.14,.26);u=np.arange(len(z))/len(z)
    e=np.where(u<p,u/p,((1-u)/(1-p)).clip(0))**(1.5 if inn else 1.7);sl=bp(white(d),2,11);x=x*e*(1+.35*np.clip(sl/sl.std(),-1.5,1.5));x=norm(eq(x,[(150,-24),(400,-6),(900,0),(4000,0 if inn else -3),(9000,-9)]))
    if wetness:x=norm(rasp(x,.35*wetness,14,38))+.35*wetness*crackle(d,24)*e
    return x
# ---------- laughs ----------
def sylls(n):
    x=src(n);e=np.convolve(np.abs(x),np.hanning(2205)/1100,'same')[::100];k=[0]+[i for i in range(6,len(e)-6) if e[i]==e[i-6:i+7].min()]+[len(e)-1];o=[]
    for a,b in zip(k,k[1:]):
        s=x[a*100:b*100]
        if .07<len(s)/SR<.6 and np.abs(s).max()>.2*np.abs(x).max():o.append(fade(s,.008,.03))
    return o
def chuckle(n,count,rate,gap,seed_,fall=.985):
    """her laugh taken apart and put back unevenly"""
    dsp.seed(seed_);S=sylls(n);o=blank(12);t=.02;r=rate;last=-1;g=.6
    for i in range(count):
        j=int(U(0,len(S)));j=(j+1)%len(S) if j==last else j;last=j;s=res(S[j],r*U(.95,1.05));g=np.clip(g+U(-.15,.2),.45,1);put(o,norm(s),t,g*(1-.45*i/count));t+=len(s)/SR*U(.72,.95)+(U(*gap) if U(0,1)<.75 else U(*gap)*3.2);r*=fall
    return o[:N(t+.05)]
PH=dict(hush=('patrol2',0,1.42),smell=('patrol3',0,2.52),soap=('patrol3',2.55,4.95),lout=('patrol0',2.62,4.3),love=('lost1',2.19,4.55),hide=('lost1',0,2.18),still=('spot3',0,1.8),pinch=('spot3',1.98,4.75),bed=('spot5',0,2.95),obo=('lockers0',2.90,6.4),saw=('lockers1',0,2.22),door=('lockers1',2.32,4.4),wicked=('stun3',1.55,5.45),hmm=('empty1',1.05,1.95),long=('patrol6',0,2.29),llong=('patrol6',2.30,5.8),there=('caught0',0,2.5),naughty=('chase3',0,2.4),come=('search0',0,2.95),unmade=('patrol7',1.84,4.6),knock=('lockers2',0,2.2))
# only joints that measure as one speaker in one breath are kept (pitch step under 2 semitones, level under 1 dB, brightness under 1 dB)
NEW={'patrol8':('Lights out. Soap and fear.',('lout','soap')),'patrol9':('One. By. One.',('obo',)),'patrol10':('Such a long, long night. Hush now.',('llong','hush')),
'spot6':('I saw that. You wicked, wicked child!',('saw','wicked')),'lost4':('Such a long night. I love hide and seek.',('long','love')),
'search4':('Hush now. I can smell you, dear.',('hush','smell')),'search5':('Knock knock. Come out, come out.',('knock','come'))}
def talk_(x):
    """first and last moment of speech, in samples"""
    e=np.convolve(x**2,np.ones(882)/882,'same');k=np.nonzero(e>np.sort(e)[-2205:].mean()*db(-27))[0];return k[0],k[-1]
def pitch(x):q=f0s(x);q=q[(q>110)&(q<430)];return np.median(q) if len(q)>5 else 0
def shade(x):X=np.abs(np.fft.rfft(x))**2;f=np.fft.rfftfreq(len(x),1/SR);return 10*np.log10(X[(f>1500)&(f<6000)].sum()/X[(f>150)&(f<1500)].sum())
def facts(x,y):return dict(level=round(loud(y)-loud(x),1),pitch=round(12*np.log2(pitch(y)/pitch(x)),1) if pitch(x) and pitch(y) else None,bright=round(shade(y)-shade(x),1))
def join(ps,name):
    """phrases into one utterance: whole sounds only, one level, closer pitch and brightness, a spoken-length pause, real tails left to ring"""
    P=[cut(*PH[k]) for k in ps];hum_='hmm' in ps
    if len(P)==1:return P[0]
    b0=facts(*P);t0=np.exp(np.mean([np.log(pitch(q)) for q in P if pitch(q)]));s0=np.mean([shade(q) for q in P]);Q=[]
    for q in P:
        q=q*db(-20-loud(q));f=pitch(q)
        if f and not hum_:q=shift(q,2**(np.clip(12*np.log2(t0/f),-1.5,1.5)/12))
        if not hum_:g=np.clip(s0-shade(q),-4,4)/2;q=eq(q,[(150,-g),(700,-g),(2000,g),(9000,g)])
        q=q*db(-20-loud(q))
        a,b=talk_(q);k=len(q)-b;q=q[max(0,a-N(.07)):];b=len(q)-k;q[b:]*=np.exp(-np.arange(k)/N(.11));Q.append((q,b,min(a,N(.07))))
    gap=U(.36,.50);q,b,_=Q[0];y,_,a=Q[1];t=b+N(gap)-a;o=np.zeros(max(len(q),t+len(y)));o[:len(q)]+=q;o[t:t+len(y)]+=y*db(-.8);print('JOIN',name,'before',b0,'after',facts(q,y),'pause %.2f'%gap,'level at joint %.0f dB'%(10*np.log10((o[max(0,t-441):t+1]**2).mean()/(q[:b]**2).mean()+1e-12)));return o
def hash_(s):return sum((i+1)*ord(c)*31 for i,c in enumerate(s))
def voices(out):
    c=lambda k:cut(*PH[k]);E={}
    for k,(t,ps) in NEW.items():# new lines, edited from phrases of the recorded ones
        dsp.seed(hash_(k));E[k]=join(ps,k)
    names=[os.path.basename(f)[:-4] for f in sorted(glob.glob(ROOT+'assets/voice/*.mp3'))]
    for n in names+list(E):
        dsp.seed(hash_(n));x=E[n] if n in E else fade(src(n),.004,.05);kind=n.rstrip('0123456789');hot=kind in('chase','spot','stun','caught','key','power')
        y=creature(x,U(.86,.92),.34 if hot else .26,.22 if hot else .34,.42 if kind in('chase','caught') else .30);out(n,done(y if hot else ghost(y)))
        txt=NEW[n][0] if n in NEW else words.TEXT[kind][int(n[len(kind):])];cs=words.starts(x,txt)
        if cs:pre=0 if hot else .38;out(n+'d',done(np.concatenate([np.zeros(N(pre)),stem(x,cs,n)]),-15.4,.10),32,[round(q+pre,3) for q in cs]);print('WORDS',n,' '.join('%s@%.2f'%(a,b) for a,b in zip(txt.replace('-',' ').split(),cs)),'end %.2f'%cs[-1])
        else:print('WORDS',n,'none')
        if not hot:y=whisper(x,.93)+.16*rasp(shift(x,.6),.9,22,40)+.10*shift(x,.88);out(n+'w',done(ghost(y,.3),-18,.05))# second take: nearly all breath
    for i,k in enumerate(('hush','there','smell','come','naughty','soap','still','love','unmade')):dsp.seed(1500+i);x=c(k);out(f'ear{i}',done(whisper(x,.96)+.05*shift(x,.8)+.15*norm(crackle(len(x)/SR+.01,9))[:len(x)]*x.std(),-19,0))
    for i,k in enumerate(('there','smell','come','still')):dsp.seed(2100+i);x=c(k);out(f'eard{i}',done(whisper(x,.70)+.35*demon(x,-11)*x.std()*3,-19,0))
    for i in range(6):dsp.seed(2150+i);q=U(.10,.22);b=breath(q,i%2==0,1.4,.7,2160+i);out(f'sw{i}',done(norm(b)+.5*norm(crackle(len(b)/SR+.01,60))[:len(b)],-21,.05))
    for i,(n,q) in enumerate((('laugh4',-9),('laugh8',-12),('laugh6',-7),('laugh10',-10))):out(f'fall{i}',drops(i,n,q))
    for i in range(11):dsp.seed(1600+i);out(f'laugh{i}',done(creature(src(f'laugh{i}'),U(.84,.94),.36,.2,.45)))
    for i,(n,k,r,g) in enumerate((('laugh5',9,.66,(.03,.12)),('laugh9',12,.60,(.02,.10)),('laugh2',8,.55,(.06,.20)),('laugh7',11,.62,(.02,.08)),('laugh10',7,.52,(.08,.26)))):# low, in the throat
        x=chuckle(n,k,r,g,1700+i);out(f'low{i}',done(rasp(x,.75,22,48)+.25*whisper(x,.9),-17,.06))
    for i,(n,r) in enumerate((('laugh4',.88),('laugh8',.80),('laugh1',.92),('laugh6',.84),('laugh9',.86))):# breaks into a wheeze, then drags air back in
        dsp.seed(1750+i);x=res(src(n),r)[:N(U(2.1,2.9))];m=len(x);k=np.clip((np.arange(m)/m-.30)/.35,0,1);sl=bp(white(m/SR+.01)[:m],5,14);w=norm(whisper(x,1.05))*(1+.4*np.clip(sl/sl.std(),-1.8,2));y=norm(rasp(x,U(.5,.8)))*np.cos(k*np.pi/2)+.62*w*np.sin(k*np.pi/2)
        b=breath(U(.9,1.3),True,1,.95,1760+i);sq=sing(grains(cut('stun0',.1,.8)),np.linspace(U(420,560),U(700,900),len(b)),np.sin(np.pi*np.linspace(0,1,len(b)))**2);out(f'wheeze{i}',done(np.concatenate([fade(y,.004,.12),np.zeros(N(U(.05,.18))),b*.32+.05*norm(sq)])))
    for i,(a,b,r) in enumerate((('laugh3','laugh0',.94),('laugh6','laugh3',.90),('laugh10','laugh7',.96),('laugh4','laugh3',.92))):# two of her at once, out of step
        dsp.seed(1800+i);x=creature(res(src(a),r),.9,.4,.2,.5);y=creature(res(src(b),r*.71),.9,.2,.3,.6);o=blank(max(len(x),len(y)+N(.4))/SR+.02);put(o,norm(x),0,1);put(o,norm(y),U(.18,.35),.55);out(f'mad{i}',done(o,-16,.14))
    for i,n in enumerate(('laugh5','laugh8','laugh1')):x=chuckle(n,6+i,.74,(.05,.16),1850+i);out(f'hush{i}',done(whisper(x,.94)+.10*x,-19,0))# laughing without a voice
    # a lullaby of my own in 3/4, hummed flat: periods of her recorded voice, darkened as if through closed lips
    g=grains(cut('empty1',1.10,1.76));g=g if len(g)>20 else grains(cut('patrol1',.05,.6));print('hum grains',len(g));B=57
    for i,ph in enumerate((((0,2),(3,1),(7,2),(5,1),(3,2),(2,1),(0,3)),((3,2),(5,1),(8,2),(7,1),(5,1),(3,1),(2,1),(3,3)),((7,2),(8,1),(7,2),(3,1),(5,2),(2,1),(0,4)),((0,1),(2,1),(3,1),(2,2),(-1,1),(0,4)))):
        dsp.seed(1900+i);F=[];Am=[];off=U(-.25,.1)
        for m,l in ph:
            q=N(l*U(.40,.47));off+=U(-.16,.12);F.append(np.full(q,B+m+off));e=np.ones(q);r=N(.07);e[:r]=np.linspace(.45,1,r);e[-r:]=np.linspace(1,.45,r);Am.append(e*U(.75,1))
        F=np.concatenate(F);A2=np.concatenate(Am);n=len(F);w=np.hanning(4801);F=conv(np.pad(F,2400,'edge'),w/w.sum())[4800:4800+n];t=np.arange(n)/SR;dr=bp(white(n/SR+.01)[:n],.4,3);F=F+.16*np.sin(2*np.pi*4.7*t+1.5*np.sin(.9*t))*np.clip(t-.4,0,1)+.22*dr/dr.std();A2[-N(.7):]*=np.linspace(1,0,N(.7));A2[:N(.15)]*=np.linspace(0,1,N(.15))
        x=norm(eq(sing(g,440*2**((F-69)/12),A2,.25),[(110,-20),(190,0),(420,1),(800,-9),(1300,-13),(2400,-15),(5000,-26)]));z=x+.12*eq(whisper(x),[(300,-12),(900,0),(3500,-6)]);out(f'hum{i}',done(np.concatenate([breath(.7,True,.4,1,1910+i)*.13,z]),-19,.16))
    for i in range(6):dsp.seed(1950+i);q=U(.9,1.5);x=np.concatenate([breath(q,True,1,.9,1951+i),np.zeros(N(U(.05,.2))),breath(q*U(1.1,1.5),False,1.3,.86,1961+i)]);out(f'wet{i}',done(x,-21,.03))
    for i,(n,a,b) in enumerate((('stun0',.08,.85),('laugh3',.2,2.3),('caught0',.1,2.2))):# the scream: her own held vowels driven up until the voice tears
        dsp.seed(1980+i);d=[1.35,1.15,1.5][i];t=np.linspace(0,1,N(d));G_=sorted(grains(cut(n,a,b)),key=lambda q:-np.abs(q[0]).max());G_=G_[:max(12,len(G_)//3)];o=np.zeros(len(t))
        for m,gn in((1,1),(1.012,.6),(.503,.30),(1.49,.22)):w=bp(white(d),3,30);o+=gn*norm(sing(G_,np.interp(t,[0,.10,.35,.75,1],[430,980,1120,930,520])*m*[1,1.08,.92][i]*(1+.007*w/w.std()),np.ones(len(t)),.12))
        o=norm(rasp(norm(o),.36,55,95));o=o+.16*norm(whisper(o,1.1));o=sat(norm(eq(o,[(150,-20),(500,0),(1500,3),(3500,5),(7000,0),(13000,-8)]))*np.interp(t,[0,.02,.5,.8,1],[0,1,1,.7,0]),2.6);out(f'scream{i}',done(o,-11,.12))
# ---------- the other one: her deep voice ----------
def sink(x,st,form):
    """down st semitones; the mouth (formants) goes down by the share 'form' of that, so it is a bigger throat, not a slowed tape"""
    r=2**(st/12);y=shift(x,r);f,k=frames(y);g,_=frames(x);E1=envel(np.abs(np.fft.rfft(f)));E0=envel(np.abs(np.fft.rfft(g)));b=np.arange(513);w=r**form;E0=np.array([np.interp(b/w,b,e) for e in E0]);m=min(len(E0),len(E1));e1=np.maximum(E1[:m],E1[:m].max(1,keepdims=True)*db(-46));G=np.clip(E0[:m]/e1,db(-20),db(16));fl=np.interp(b*SR/1024,[0,420,700],[1.1,1.1,0]);return ola(np.fft.rfft(f[:m])*np.maximum(G,fl),len(x))# the new low partials lie under anything she ever sang: never filter them away
def demon(x,st):
    n=len(x);x=x*db(-20-loud(x));a=sink(x,st,.70);d=N(.013);b=np.concatenate([np.zeros(d),sink(x,st+.45,.76)])[:n];s=eq(rasp(sink(x,st-12,.5),.7,20,34),[(35,-20),(60,0),(420,0),(1100,-14),(3000,-30)])
    o=.80*a+.20*rasp(a,.75,28,52)+.42*b+.50*s*(a.std()/(s.std()+1e-9))*.7+.14*whisper(x,.78)+.30*eq(x,[(1800,-40),(3200,0),(12000,0)])# her own consonants stay, for the words
    return sat(norm(eq(o,[(45,-20),(75,0),(180,2),(450,0),(1200,-1),(2600,-3),(3600,0),(7000,-1),(14000,-8)])),1.2)
def stem(x,cuts,name):
    """the whole line in the deep voice, same timing, each word at its own depth"""
    D=[demon(x,q) for q in(-6.5,-9,-12)];t=np.arange(len(x))/SR;o=np.zeros(len(x));last=-1;edges=[-9]+cuts[1:-1]+[1e9]
    D=[y*db(-20-loud(y)) for y in D]
    for a,b in zip(edges,edges[1:]):
        k=int(U(0,3));k=(k+1)%3 if k==last else k;last=k;o+=D[k]*np.clip((t-a)/.018+.5,0,1)*np.clip((b-t)/.018+.5,0,1)
    return o
def glitch(i):
    """a picture tearing: a snatch of her deep breath or whisper, stuttered, held and gated"""
    dsp.seed(2300+i);d=[.12,.16,.22,.30,.42,.55,.75,.98][i];s=breath(1.2,i%2==0,1,.62,2350+i) if i%3!=1 else norm(demon(cut(*PH[('smell','hush','there')[i%3]])[N(.25):N(1.6)],-11));s=np.concatenate([s,s]);o=np.zeros(N(d)+3000);p=0;q=int(U(0,N(.3)))
    while p<N(d):
        g=N(U(.012,.055));rep=int(U(1,5));gr=s[q:q+g]*np.minimum(1,np.minimum(np.arange(g),np.arange(g)[::-1])/40);m=U(0,1);hold=int(U(3,22))
        if m<.45:gr=np.repeat(gr[::hold],hold)[:g]
        if m>.8:gr=gr*0
        for _ in range(rep):
            if p<N(d):o[p:p+len(gr)]+=gr*U(.5,1);p+=g
        if U(0,1)<.5:k=N(U(.004,.02));h=int(U(4,40));z=np.repeat(dsp.rng.choice([-1,-.4,.3,1],k//h+1),h)[:k];a=max(0,min(p,N(d))-k);o[a:a+k]+=z*U(.12,.35)*np.hanning(k)**.4
        q=int(U(0,N(1.1)))
    o=o[:N(d)];o=o+.5*norm(s[:N(d)])*np.linspace(1,.2,N(d));return fade(eq(sat(norm(o),1.4),[(60,-14),(120,0),(3500,0),(8000,-7),(14000,-16)]),.002,.03)
def drops(i,n,st):
    """a laugh that falls through the floor halfway"""
    dsp.seed(2200+i);x=src(n);a=creature(x,.92,.3,.2,.4);b=demon(x,st);a=a*db(-20-loud(a));b=b*db(-20-loud(b));e=np.convolve(np.abs(x),np.hanning(2205),'same');m=len(x);k=int(.42*m)+int(e[int(.42*m):int(.60*m)].argmin());w=np.clip((np.arange(m)-k)/N(.03)+.5,0,1);return done(a*(1-w)+b*w*db(1),-16,.12)
