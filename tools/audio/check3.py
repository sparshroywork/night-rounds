# The deep twins: same timing and words as the line? really lower? Plus glitches.
import sys,os,glob,json;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
from dsp import *
import people as p,dsp
env_=lambda x:np.log10(np.convolve(x**2,np.ones(1323)/1323,'same')[::220]+1e-4)
C=[];
for f in sorted(glob.glob(H+'work/voice/*d.json')):
    n=os.path.basename(f)[:-6];a=load(H+f'work/voice/{n}.mp3');b=load(f[:-5]+'.mp3');k=min(len(a),len(b));ea,eb=env_(a[:k]),env_(b[:k]);best=max((np.corrcoef(ea[12:-12],np.roll(eb,s)[12:-12])[0,1],s*5) for s in range(-8,9))
    F=lambda x:(lambda X,fr:(X*fr)[(fr>200)&(fr<5000)].sum()/X[(fr>200)&(fr<5000)].sum())(np.abs(np.fft.rfft(x))**2,np.fft.rfftfreq(len(x),1/SR));low=lambda x:(lambda X,fr:100*X[(fr>50)&(fr<150)].sum()/X.sum())(np.abs(np.fft.rfft(x))**2,np.fft.rfftfreq(len(x),1/SR));C.append((best[0],best[1],loud(b)-loud(a),len(b)-len(a),low(a),low(b),F(a),F(b),n,np.abs(b).max(),np.isfinite(b).all()))
print('> stems',len(C),'envelope match min/mean %.2f/%.2f'%(min(c[0] for c in C),np.mean([c[0] for c in C])),'worst',[(c[8],round(c[0],2)) for c in sorted(C)[:4]],'lag ms',min(c[1] for c in C),max(c[1] for c in C),'length diff',{c[3] for c in C},'loudness diff %.1f..%.1f'%(min(c[2] for c in C),max(c[2] for c in C)))
print('> 50-150 Hz share: line %.0f%%, deep %.0f%%; centre of 0.2-5 kHz: %.0f Hz, %.0f Hz; finite'%tuple(np.mean([c[i] for c in C]) for i in(4,5,6,7)),all(c[10] for c in C))
for i in range(8):x=load(H+f'work/fx/glitch{i}.mp3');print('> glitch',i,'%.2f s L %.1f'%(len(x)/SR,loud(x)))

_w=np.hanning(3528);_wa=np.fft.irfft(np.abs(np.fft.rfft(_w,8192))**2)
def f0(x):
    o=[]
    for i in range(0,len(x)-3528,882):
        w=x[i:i+3528]*np.hanning(3528)
        if w.std()<.25*x.std():continue
        a=np.fft.irfft(np.abs(np.fft.rfft(w,8192))**2);lo,hi=int(SR/600),int(SR/45);a=a/np.maximum(_wa,_wa[0]*.02);q=a[lo:hi];g=[i for i in range(1,len(q)-1) if q[i]>=q[i-1] and q[i]>=q[i+1] and q[i]>.93*q.max()] or [int(q.argmax())];k=lo+g[0]
        if a[k]>.45*a[0]:o.append(SR/k)
    return np.median(o) if o else 0
def form(x):
    E=np.median(p.envel(np.abs(np.fft.rfft(p.frames(x)[0]))),0);b=np.arange(513)*SR/1024;m=(b>250)&(b<3000);return (E[m]*b[m]).sum()/E[m].sum()
p.ROOT=H+'../../'
for n in('patrol3','spot1','chase0','lost1','stun3'):
    x=p.src(n);dsp.seed(5);print('> voice',n,'f0 %.0f, formant centre %.0f'%(f0(x),form(x)),' | '.join('%g st: f0 %.0f centre %.0f'%(q,f0(p.sink(x,q,.70)),form(p.sink(x,q,.70))) for q in(-6.5,-9,-12)))
for i in range(4):x=load(H+f'work/voice/fall{i}.mp3');k=len(x);print('> fall',i,'f0 first part %.0f, last part %.0f'%(f0(x[:int(.38*k)]),f0(x[int(.58*k):int(.9*k)])))
