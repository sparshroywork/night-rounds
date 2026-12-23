# Checks every cut used for the spliced lines: level at the cut, room tail, pitch, loudness, speech band balance.
import sys,os;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
from dsp import *
import people as p
p.ROOT=H+'../../'
def prof(x,h=.01):k=N(h);n=len(x)//k;return 20*np.log10(np.sqrt((x[:n*k].reshape(n,k)**2).mean(1))+1e-6)
for k,(f,a,b) in p.PH.items():
    x=p.src(f);e=prof(x);pk=np.sort(e)[-5:].mean();e-=pk;y=x[N(a):N(b)];q=p.f0s(y);q=q[q>0];w=lambda t:e[max(0,int((t-.2)/.01)):int((t+.2)/.01)]
    X=np.abs(np.fft.rfft(y))**2;fr=np.fft.rfftfreq(len(y),1/SR);tilt=10*np.log10(X[(fr>1500)&(fr<6000)].sum()/X[(fr>150)&(fr<1500)].sum())
    print('>',f'{k:8s} {f:9s} {a:.2f}-{b:.2f} of {len(x)/SR:.2f} L {loud(y):5.1f} tilt {tilt:5.1f} f0 all {np.median(q):.0f} start {np.median(q[:12]):.0f} end {np.median(q[-12:]):.0f} | before cut-in',' '.join('%d'%v for v in w(a)[::2]),'| round cut-out',' '.join('%d'%v for v in w(b)[::2]))
