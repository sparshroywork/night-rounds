# How alike are neighbouring steps? 1 = the same recording.
import sys,os;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
from dsp import *
def feat(n):
    x=load(H+f'work/fx/{n}.mp3');x=np.pad(x,(0,20000))[:N(.26)];o=[]
    for i in range(0,len(x)-512,220):X=np.abs(np.fft.rfft(x[i:i+512]*np.hanning(512)))**2;o.append([np.log10(X[a:b].mean()+1e-5) for a,b in((1,2),(2,3),(3,5),(5,8),(8,13),(13,22),(22,40),(40,80),(80,160))])
    return np.array(o)
def wave(n):x=load(H+f'work/fx/{n}.mp3')[:N(.12)];return x/np.sqrt((x**2).sum())
for k in('walk','run','heel','heelrun'):
    F=[feat(f'{k}{i}') for i in range(10)];Wv=[wave(f'{k}{i}') for i in range(10)];m=np.mean(F,0);lr=[(i,j) for i in range(0,10,2) for j in range(1,10,2)];sim=lambda i,j:np.corrcoef((F[i]-m).ravel(),(F[j]-m).ravel())[0,1];xc=lambda i,j:np.abs(np.fft.irfft(np.fft.rfft(Wv[i],16384)*np.conj(np.fft.rfft(Wv[j],16384)))).max()
    print('>',k,'neighbours: waveform match max %.2f mean %.2f, character match max %.2f'%(max(xc(*q) for q in lr),np.mean([xc(*q) for q in lr]),max(sim(*q) for q in lr)),'mean level difference dB %.1f'%np.mean([np.abs((F[i]-F[j])*10).mean() for i,j in lr]))
