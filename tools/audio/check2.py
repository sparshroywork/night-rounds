# Footfall, heart and voice measurements.
import sys,os,glob;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
from dsp import *
import people
B=[(20,80),(80,300),(300,800),(800,1500),(1500,5000),(5000,12000)]
def L(n):return load(H+f'work/{n}.mp3')
def row(n):
    x=L('fx/'+n);X=np.abs(np.fft.rfft(x))**2;f=np.fft.rfftfreq(len(x),1/SR);e=np.convolve(np.abs(x),np.ones(44)/44,'same');p=int(e[:N(.06)].argmax());a=int(np.nonzero(e>.1*e[p])[0][0]);en=np.convolve(x**2,np.ones(220)/220,'same');dcy=next((i for i in range(p,len(x)) if en[i:i+N(.012)].max()<en[p]*.01),len(x));k=p+N(.035);t2=k+int(e[k:].argmax())
    W=np.abs(np.fft.rfft(x[:N(.25)],32768));W=np.convolve(W**2,np.ones(9)/9,'same');g=W[200:6000];flat=np.exp(np.log(g+1e-12).mean())/g.mean();print('>',f'{n:9s} rise {1000*(p-a)/SR:4.1f} ms, -20 dB at {1000*(dcy-p)/SR:4.0f} ms, second hit +{1000*(t2-p)/SR:4.0f} ms {20*np.log10(e[t2]/e[p]):5.1f} dB, flat {flat:.2f}, bands',' '.join('%2d%%'%(100*X[(f>=a)&(f<b)].sum()/X.sum()) for a,b in B))
print('> bands Hz',B)
for k in('walk','run','heel','heelrun'):
    for i in range(10):row(f'{k}{i}')
for k in('lub','dub'):
    for i in range(5):
        x=L(f'fx/{k}{i}');X=np.abs(np.fft.rfft(x))**2;f=np.fft.rfftfreq(len(x),1/SR);b=lambda a,c:100*X[(f>=a)&(f<c)].sum()/X.sum();print('>',k,i,'25-120 %.0f%% 150-400 %.1f%% >400 %.2f%% crest %.1f'%(b(25,120),b(150,400),b(400,20000),20*np.log10(np.abs(x).max()/x.std())))
for f in sorted(glob.glob(H+'work/voice/*.mp3')):
    n=os.path.basename(f)[:-4];x=load(f);p=people.f0s(x);q=p[p>0]
    if n.startswith(('low','wheeze','mad','hush','hum','wet','scream','ear','laugh1','patrol')):print('>',f'{n:9s} {len(x)/SR:4.1f}s L {loud(x):5.1f} pk {20*np.log10(np.abs(x).max()):5.1f} voiced {100*len(q)/len(p):3.0f}% f0',(np.percentile(q,[10,50,90]).round() if len(q)>4 else '-'),'NAN' if not np.isfinite(x).all() else '')
