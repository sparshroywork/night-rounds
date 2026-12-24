# The landing page's music: "Haunting piano" by Emma_MA, public domain (CC0), https://opengameart.org/content/haunting-piano
#   put the download at tools/audio/work/haunting/haunting_piano.mp3, then
#   blender -b --factory-startup -P tools/audio/title.py        writes assets/hd/audio/title.mp3
# Only the silence round it is cut and the level set. It turns on a bar line, the last chord ringing on under the start.
import sys,os;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
from dsp import *
x=load(H+'work/haunting/haunting_piano.mp3',ch=2);first,bar,bars,lead,pad=1.58,3.159,17,.25,.15# seconds; lead = quiet before the first note
a=N(first-lead);n=N(bar*bars);o=x[:,a:a+n].copy();t=x[:,a+n:];k=min(t.shape[1],n);o[:,:k]+=t[:,:k]*np.linspace(1,0,k)**.5
o*=db(-20-loud(o));q=N(pad);assert np.abs(o).max()<.95
save(np.concatenate([o[:,-q:],o,o[:,:q]],-1),H+'../../assets/hd/audio/title.mp3',160)
print('TITLE loop',n/SR,'s peak %.2f loudness %.1f'%(np.abs(o).max(),loud(o)),'at the join',[round(float(10*np.log10((s**2).mean()+1e-12))) for s in(o[:,-N(.2):],o[:,:N(.2)])],'step %.5f'%np.abs(o[:,0]-o[:,-1]).max())
y=load(H+'work/fx/glitch5.mp3');S=np.abs(np.fft.rfft(y))**2;f=np.fft.rfftfreq(len(y),1/SR);print('glitch energy above 3 kHz %.0f%%'%(100*S[f>3000].sum()/S.sum()))
