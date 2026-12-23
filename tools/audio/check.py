# Measures every built sound: length, peak, loudness, spectral centroid, time to peak, -20 dB decay; loop seams.
import sys,os,glob,json;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
from dsp import *
for d in('fx','loops','music','voice'):
    for f in sorted(glob.glob(H+f'work/{d}/*.mp3')):
        x=load(f,'',2);m=np.abs(x).max(0);n=os.path.basename(f)[:-4];S=np.abs(np.fft.rfft(x.mean(0)))**2;fr=np.fft.rfftfreq(x.shape[-1],1/SR);p=int(m.argmax());e=np.sqrt(np.convolve(x.mean(0)**2,np.ones(441)/441,'same'));k=np.nonzero(e>e.max()*.1)[0];bad='' if np.isfinite(x).all() else 'NAN'
        s=f'{n:14s} {len(m)/SR:6.2f}s pk {20*np.log10(m.max()+1e-9):6.1f} L {loud(x):6.1f} cent {(S*fr).sum()/S.sum():6.0f} tpk {p/SR:5.2f} -20dB span {k[0]/SR:5.2f}-{k[-1]/SR:5.2f} <150Hz {100*S[fr<150].sum()/S.sum():3.0f}% {bad}'
        j=f[:-4]+'.json'
        if os.path.exists(j):
            L=json.load(open(j));a=N(.15);b=a+N(L);y=x[:,a:b];z=np.concatenate([y[:,-2000:],y[:,:2000]],-1);D=np.abs(np.diff(z)).max(0);w=N(.05);r=lambda q:20*np.log10(np.sqrt((q**2).mean())+1e-9)
            s+=f' LOOP {L:.3f} seam jump {D[1999]:.4f} vs typical max {np.sort(np.abs(np.diff(y)).max(0))[int(.999*(y.shape[-1]-1))]:.4f} rms before/after {r(y[:,-w:]):.1f}/{r(y[:,:w]):.1f}'
        print('>',s)

import dsp
E=lambda x:np.convolve(np.abs(x),np.ones(441)/441,'same')[::220]
w=[]
for f in sorted(glob.glob(H+'work/voice/*.mp3')):
    n=os.path.basename(f);o=H+'../../assets/'+('audio/' if 'laugh' in n else 'voice/')+n;a,b=E(load(o)),E(load(f));k=min(len(a),len(b));best=max((np.corrcoef(np.roll(a[:k],s),b[:k])[0,1],s) for s in range(-8,9));w.append((best[0],best[1]*5,(len(b)-len(a))*5,n))
print('> envelope match with originals, worst five (r, lag ms, length change ms):',sorted(w)[:5],'max lag',max(abs(x[1]) for x in w))
