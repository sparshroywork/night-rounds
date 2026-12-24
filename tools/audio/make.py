# Builds every sound in assets/hd/audio:  blender -b --factory-startup -P tools/audio/make.py -- [fx|loops|voice|music|pack|all]
import sys,os,json,struct,glob;H=os.path.dirname(os.path.abspath(__file__))+os.sep;sys.path.insert(0,H)
import dsp;from dsp import *
import people
ROOT=os.path.abspath(H+'../..')+os.sep;WK=H+'work'+os.sep;OUT=ROOT+'assets/hd/audio'+os.sep;OA=ROOT+'assets/audio'+os.sep
WHAT=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []) or ['all'];A='all' in WHAT
WARD=ir(1.5,1.15,.45,[(.5,.011),(.4,.019),(.3,.029),(.22,.043)],1);CORR=ir(3.0,2.7,.8,[(.55,.007),(.4,.014),(.32,.047),(.26,.094),(.2,.141)],2)
people.ROOT=ROOT;people.WARD=WARD
def fx(n,x,k=64,p=-3,sr=SR):save(peak(fade(x),p),WK+f'fx/{n}.mp3',k,sr)
def noise(d,lo,hi,e):return bp(white(d),lo,hi)*e
def tine(f,d,g=1):return modal([f,f*2.756,f*5.404,f*1.004],[d,d*.3,d*.1,d*.8],[g,g*.35,g*.16,g*.3],d*4)
def saw(f,d,det=0,h=40):
    t=T(d);ph=2*np.pi*np.cumsum(f*(1+det)*np.ones(len(t)))/SR+U(0,6.28);o=np.zeros(len(t));f=np.max(f)
    for k in range(1,h):
        if f*k>9000:break
        o+=np.sin(k*ph)/k
    return o
def strings(fs,d,bright=3200,n=4,trem=0):
    o=blank(d,True);t=T(d)
    for f in fs:
        for v in range(n):
            vib=f*(1+.0035*np.sin(2*np.pi*U(4.6,6.2)*t+U(0,6))+.0015*bp(white(d),.5,4)*20);s=saw(vib,d,U(-.005,.005));p=U(.15,.85);o+=np.stack([s*np.sqrt(1-p),s*np.sqrt(p)])
    if trem:o*=.55+.45*np.sin(2*np.pi*trem*t+.6*np.sin(5*t))
    o+=.05*noise(d,1800,6000,np.ones(N(d)));o=eq(o,[(60,-8),(180,0),(380,2),(700,-1),(bright,0),(bright*2,-14),(bright*4,-34)]);return o/np.abs(o).max()
def rng_(n,r):return np.repeat(dsp.rng.standard_normal(n//(SR//r)+1),SR//r)[:n]
def creak(d,rate,amp,f0=300,t0=.03,jit=.06,wood=False):
    fs=f0*np.array([1,1.62,2.35,3.4,4.9,6.7,9.1])*(1+dsp.U(-.05,.05,7));am=np.array([.6,1,.9,.7,.5,.25,.12]) if not wood else np.array([1,.9,.5,.25,.12,.05,.02])
    return tap(stickslip(d,rate,amp,jit),modal(fs,t0*np.array([1.3,1,.8,.6,.5,.35,.3]),am,.25))
def latch(s=1):
    o=blank(.16);m=modal([1450*s,2380*s,3720*s,5300*s,7100*s],[.018,.014,.010,.007,.005],[1,.8,.7,.5,.3],.12);put(o,tap(hit(.35),m),0);put(o,tap(hit(.35),m),U(.028,.04),.7);put(o,modal([210*s],[.02],[1],.1),0,.3);return o/np.abs(o).max()
def locker_bang(k):
    p=plate(82,95,3.3,.42,.40,1.2);b=tap(hit(1.3/k),p);b=b/np.abs(b).max();o=blank(1.3);put(o,b,0,1);put(o,modal([72,104],[.10,.07],[1,.7],.5),0,.22)
    for i in range(7):put(o,b*1,.035+i*U(.028,.05),.32*.62**i)# the door rattles in its frame
    return eq(o,[(40,-10),(80,0),(300,1),(5000,-3),(12000,-14)])
if A or 'fx' in WHAT:
    for i in range(10):fx(f'walk{i}',people.shoe(0,i),64);fx(f'run{i}',people.shoe(1,i),64);fx(f'heel{i}',people.heel(0,i),64);fx(f'heelrun{i}',people.heel(1,i),64)
    for i in range(8):fx(f'glitch{i}',people.glitch(i),64)
    for i in range(5):fx(f'lub{i}',people.heart(0,i),64);fx(f'dub{i}',people.heart(1,i),64)
    for i in range(5):
        dsp.seed(300+i);d=.42;x=noise(d,900,5200,env(d,[(0,0),(U(.08,.14),1),(.22,.35),(.30,.55),(d,0)],1.6))*(1+.5*bp(white(d),8,40)*12)# soft fabric only: ringing notes here made every step jingle
        fx(f'cloth{i}',peak(x,-3),48,-6)
    for i in range(2):
        dsp.seed(500+i);o=blank(1.35);put(o,latch(),0,.8);put(o,creak(.75,[(0,95),(.3,U(170,230)),(.75,U(110,150))],[(0,0),(.08,.7),(.4,1),(.7,.25),(.75,0)],420,.03),.10,.40);put(o,plate(75,60,3.3,.25,.7,.8),.10,.16);put(o,locker_bang(.6),.86,.22);fx(f'locker_open{i}',o)
        o=blank(1.6);put(o,creak(.24,[(0,140),(.24,230)],[(0,.2),(.15,1),(.24,0)],420,.025),0,.3);put(o,locker_bang(1.1),.22,1);put(o,latch(.9),.235,.7);fx(f'locker_close{i}',wet(o,WARD,.10,1.6).mean(0))
        dsp.seed(520+i);d=1.15;o=noise(d,350,2600,env(d,[(0,0),(.12,1),(.3,.35),(.5,.8),(.72,.25),(.9,.4),(d,0)],1.4))*(1+.6*bp(white(d),6,30)*14);o=peak(o,-6)
        for tt in(.08,.46,.80):put(o,modal([U(70,95),U(150,190)],[.05,.03],[1,.6],.25),tt+U(0,.04),.22)# elbows and knees on the floor
        for tt in(.55,.72):put(o,creak(.22,[(0,U(260,380)),(.22,U(300,460))],[(0,0),(.05,1),(.22,0)],700,.05,.03),tt,.22)# springs above
        fx(f'bed{i}',o)
    dsp.seed(540)
    for n,g in(('drawer_open',1),('drawer_close',.9)):
        s=load(OA+n+'.mp3','afftdn=nr=8:nf=-45');s=eq(s,[(50,-14),(90,0),(180,3),(900,0),(3000,2),(8000,1),(14000,-6)]);o=blank(len(s)/SR+.35);put(o,s/np.abs(s).max(),0)
        t0=int(np.argmax(np.abs(s)))/SR;put(o,tap(hit(2.5),modal([118,196,310,470,820],[.06,.045,.03,.02,.01],[1,.8,.5,.4,.2],.3)),max(0,t0-.001),.30);fx(n,limit(peak(comp(o,-18,2,.02,False),0),-3),64)
    for i in range(4):# hands through tins, glass and paper
        dsp.seed(550+i);d=.95;o=blank(d)
        for _ in range(int(U(5,8))):
            tt=U(0,.7);k=int(U(0,4))
            if k==0:f=U(1900,3400);put(o,tap(hit(.5),modal([f,f*2.32,f*4.25],[.06,.03,.012],[1,.5,.25],.25)),tt,U(.15,.4))# glass
            elif k==1:put(o,tap(hit(.9),plate(U(500,800),20,1.4,.05,.3,.2)),tt,U(.1,.25))# tin
            elif k==2:q=U(.08,.2);put(o,noise(q,2200,8000,env(q,[(0,0),(q*.3,1),(q,0)]))*np.abs(rng_(N(q),300)),tt,U(.1,.25))# paper
            else:put(o,tap(hit(2),modal([U(240,320),U(420,520),U(900,1100)],[.025,.018,.01],[1,.7,.4],.15)),tt,U(.3,.6))# wood
        fx(f'rummage{i}',o)
    for i in range(2):
        dsp.seed(570+i);o=blank(1.0);put(o,noise(.35,1500,6000,env(.35,[(0,0),(.1,1),(.35,0)],1.5)),0,.10)
        for q in range(5):put(o,tap(hit(1.2),modal([U(620,900),U(1500,1900)],[.02,.012],[1,.6],.1)),.12+.07*q**.8*1.2+U(0,.012),.35*.72**q)# something small rolls and stops
        put(o,tap(hit(3),modal([185,290,430,690],[.05,.04,.03,.02],[1,.8,.5,.3],.3)),.55,.6);fx(f'drawer_bare{i}',o)# not 'empty': her voice lines use that name
    dsp.seed(580);o=blank(2.2,True)
    for j,(tt,f) in enumerate(((0,2850),(.06,3520),(.15,2850))):put(o,tap(hit(.25),modal([f,f*2.32,f*4.1],[.16,.07,.03],[1,.45,.2],.7)),tt,.35)
    for j,(tt,f) in enumerate(((.22,587.3),(.34,880),(.46,1174.7))):put(o,tine(f,.55),tt,.22)
    fx('found',wet(o,WARD,.28,2.2),72)
    dsp.seed(590);o=blank(1.5)# glass neck snaps, then ammonia vents
    for tt,g in((0,1),(.006,.6),(.017,.45),(.05,.2),(.09,.14)):f=U(3300,4600);put(o,tap(hit(.12,hard=3),modal([f,f*1.58,f*2.36,f*3.1],[.03,.02,.012,.008],[1,.8,.6,.4],.15)),tt,g)
    put(o,noise(.03,2500,14000,ad(.03,.0002,.004)),0,.5);put(o,noise(1.4,3800,13000,env(1.4,[(0,0),(.03,1),(.2,.5),(.7,.2),(1.4,0)],1.3)),.03,.20);put(o,noise(.5,700,2500,env(.5,[(0,0),(.05,1),(.5,0)])),.04,.10);fx('snap',o,72)
    dsp.seed(600);o=blank(1.1);br=modal([1180,1930,2870,4120,5650],[.11,.08,.05,.035,.02],[1,.7,.6,.4,.3],.5);ce=modal([720,1340,2210,3400],[.02,.015,.01,.006],[1,.8,.5,.3],.12)
    put(o,tap(hit(.6),ce),0,1);put(o,tap(hit(.4),br),.004,.45);put(o,tap(hit(.8),ce),.075,.55);put(o,tap(hit(.4),br),.08,.25);put(o,noise(.3,700,3600,env(.3,[(0,0),(.08,1),(.3,0)],1.5)),.05,.06);fx('fuse_take',o)
    for i in range(3):# scrape in, brass jaws clamp, then current finds a path
        dsp.seed(610+i);o=blank(1.9);put(o,creak(.16,[(0,300),(.16,520)],[(0,.2),(.1,1),(.16,.2)],900,.012,.15),0,.28);put(o,tap(hit(.7),ce),.03,.4)
        K=tap(hit(1.0),ce);J=tap(hit(.7),br);B=tap(hit(3),plate(95,60,1.6,.22,.6,.9));B/=np.abs(B).max();put(o,K,.20,1);put(o,J,.203,.4);put(o,B,.20,.65);put(o,modal([84,128],[.07,.05],[1,.7],.4),.20,.2);put(o,K,.255,.6);put(o,J,.258,.22)
        t=T(1.4);bz=np.sign(np.sin(2*np.pi*50*t))*np.abs(np.sin(2*np.pi*50*t))**.3;bz=eq(bz,[(50,-12),(100,-3),(600,0),(2400,4),(6000,0),(12000,-12)])*env(1.4,[(0,0),(.02,1),(.12,.25),(.2,.8),(.28,.2),(1.4,0)],1.2);ark=noise(.45,1800,12000,env(.45,[(0,1),(.45,0)],2))*(np.abs(rng_(N(.45),180))>1.05);put(o,bz,.23,.24+.05*i);put(o,ark,.215,.35);fx(f'fuse_fit{i}',wet(o,WARD,.10,1.9).mean(0),72)
    dsp.seed(620);o=blank(.5)
    for tt,g in((0,1),(.13,.8)):put(o,tap(hit(3.5,hard=.5),modal([205,310,470,730],[.05,.035,.025,.015],[1,.8,.5,.3],.25)),tt,g)
    put(o,noise(.14,500,2200,env(.14,[(0,0),(.05,1),(.14,0)])),.02,.08);fx('deny',o,48);o2=blank(.7);put(o2,tap(hit(.6),ce),0,.6);put(o2,tap(hit(.6),ce),.09,.45);put(o2,o,.12,1);fx('full',o2,56)
    for n,s in(('torch_on',1),('torch_off',.86)):dsp.seed(630);o=blank(.14);m=modal([980*s,2150*s,3900*s,6200*s],[.009,.006,.004,.003],[1,.8,.5,.3],.06);put(o,tap(hit(.3),m),0,.55);put(o,tap(hit(.3),m),.021,1);put(o,modal([240*s],[.012],[1],.06),.021,.5);fx(n,o,56)
    dsp.seed(640);o=blank(.9);put(o,noise(.25,900,5000,env(.25,[(0,0),(.12,1),(.25,0)],1.5)),0,.10)
    for tt in(.10,.16,.27,.33):f=U(2600,4300);put(o,modal([f,f*1.51,f*2.2],[.05,.03,.02],[1,.6,.3],.3),tt,.22)
    put(o,tap(hit(.5,hard=2),modal([1500,2650,4100],[.012,.008,.005],[1,.7,.4],.06)),.21,.7);fx('card',o)
    def bleep(f,d,g=1):t=T(d);x=np.sin(2*np.pi*f*t)+.28*np.sin(6*np.pi*f*t)+.08*np.sin(10*np.pi*f*t);return bp(x*env(d,[(0,0),(.003,1),(d-.01,1),(d,0)]),500,7000)*g
    o=blank(.7);put(o,bleep(2093,.09),0);put(o,bleep(2637,.16),.12);put(o,latch(.5),.33,.4);fx('beep_ok',o,56);o=blank(.6)
    for tt in(0,.17,.34):put(o,bleep(415,.12),tt,1)
    fx('beep_bad',o,48)
    dsp.seed(650);o=blank(3.6)# magnet lets go, then the ironwork swings
    P=tap(hit(3),plate(46,80,2.2,.6,.55,1.6));P/=np.abs(P).max();put(o,P,0,.9);put(o,modal([58,87],[.14,.1],[1,.7],.7),0,.22);put(o,latch(.7),.01,.6);put(o,latch(.6),.14,.4)
    put(o,creak(2.6,[(0,38),(.5,70),(1.1,118),(1.7,92),(2.2,140),(2.6,100)],[(0,0),(.15,.6),(.8,1),(1.2,.45),(1.8,.9),(2.4,.3),(2.6,0)],330,.06,.05),.35,.85);put(o,creak(1.5,[(0,320),(.8,540),(1.5,430)],[(0,0),(.4,.8),(.9,.3),(1.2,.7),(1.5,0)],1100,.05,.02),1.2,.2);put(o,P,3.05,.35);fx('gate',wet(o,CORR,.13,3.6).mean(0))
    for i in range(2):dsp.seed(660+i);d=1.15;o=creak(d,[(0,U(45,60)),(.4,U(95,130)),(.8,U(75,95)),(d,U(110,150))],[(0,0),(.15,.8),(.5,1),(.8,.4),(1,.6),(d,0)],U(300,380),.045,.06);put(o,latch(.8),0,.25);fx(f'creak{i}',o)
    for i in range(2):dsp.seed(670+i);o=wet(locker_bang(1.4),CORR,.16,2.0).mean(0);fx(f'slam{i}',limit(sat(peak(o,0),1.8),-2.5),64,-2.5)
    # generator: three kicks of the starter, then it catches and climbs to speed
    dsp.seed(680);d=4.6;t=T(d);fr=np.interp(t,[0,.25,.5,.9,1.15,1.5,1.9,2.6,3.4,d],[3,7,4,8,4.5,9,13,21,25,25]);ph=np.cumsum(fr)/SR;am=np.interp(t,[0,.05,.35,.5,.6,.95,1.1,1.25,1.7,2.0,3.2,4.0,d],[0,.8,.7,.2,.8,.75,.2,.8,1,1.3,1,1,.75])
    imp=np.zeros(len(t));i=np.nonzero(np.diff(np.floor(ph))>0)[0];imp[i]=1+U(-.15,.15,len(i));i2=np.nonzero(np.diff(np.floor(ph+.5))>0)[0];imp[i2]=.55
    eng=modal([47,71,103,158,236,370,610,980],[.035,.03,.026,.02,.016,.011,.007,.004],[1,.9,.9,.7,.5,.4,.3,.2],.2);o=conv(imp,eng)[:len(t)]*am*2+noise(d,300,3000,am*.12)*(1+1.2*np.sin(2*np.pi*ph)**8);o+=plate(62,70,1.7,.5,.6,d)*.4+.12*np.sin(2*np.pi*100*t)*env(d,[(0,0),(1.9,0),(3.2,1),(d,1)])
    wh=np.sin(2*np.pi*np.cumsum(fr*17)/SR);o=o/np.abs(o).max();o=o*.7+.8*bp(np.tanh(3*o),160,1400)+.05*wh*am;o=o*np.interp(t,[0,3.0,d],[1,1,0])**1.5;fx('gen_start',limit(sat(peak(wet(o,WARD,.10,d).mean(0),0),1.7),-2),80,-2)
    for i in range(3):# tube strikes: starter ticks, failed glows, then it holds
        dsp.seed(690+i);d=1.7;o=blank(d);t=T(d);b=eq(np.sign(np.sin(2*np.pi*100*t))*.5+.5*np.sign(np.sin(2*np.pi*50*t)),[(50,-24),(100,0),(400,-3),(1600,2),(5000,0),(11000,-10)]);e=np.zeros(len(t));tt=0
        while tt<.95:q=U(.02,.07);e[N(tt):N(tt+q)]=U(.4,1);put(o,tap(hit(.25),modal([2300,3900,5700,7800],[.03,.022,.014,.008],[1,.8,.5,.3],.15)),tt,U(.3,.7));tt+=q+U(.05,.22)
        e[N(1.0):]=np.exp(-(t[N(1.0):]-1)/.28);put(o,b*e*np.interp(t,[0,.9,1.0,1.3],[1,1,.6,0]),0,.09);put(o,tap(hit(1.5),plate(210,40,3,.25,.5,.6)),1.0,.4);fx(f'tube{i}',o)
    # roller shutter, seven seconds
    dsp.seed(700);d=7.0;t=T(d);sp=np.interp(t,[0,.35,.8,6.3,6.9,7],[0,.5,1,1,.75,.6]);o=np.zeros(len(t));mt=np.cumsum(sp*49)/SR;
    for k,g in((1,.5),(2,1),(3,.5),(4,.6),(6,.35),(8,.2),(17,.14),(23,.08)):o+=g*np.sin(2*np.pi*k*mt+U(0,6))*(1+.2*np.sin(2*np.pi*mt/6.1))
    o=o*sp*.09;sl=plate(82,90,4,.16,.45,.5);sl/=np.abs(sl).max();tt=.3
    while tt<6.85:put(o,tap(hit(U(1.2,2.6)),sl),tt,U(.12,.34));put(o,modal([U(60,75)],[.05],[1],.2),tt,U(.02,.05));tt+=U(.085,.15)/max(.5,np.interp(tt,t[::100],sp[::100]))
    o+=noise(d,120,900,sp*.5)*(1+.6*np.sin(2*np.pi*mt/3.7))*.5+noise(d,1500,5000,sp*.09)*(1+.8*np.sin(2*np.pi*mt/3.7)**3)
    for a,q,f in((.9,1.3,620),(2.7,.9,760),(3.9,1.7,560),(6.0,.8,820)):put(o,creak(q,[(0,f*.45),(q*.5,f*.62),(q,f*.5)],[(0,0),(q*.3,1),(q*.7,.6),(q,0)],f*1.5,.05,.02),a,.24)
    fx('shutter',limit(sat(peak(wet(o,CORR,.10,d).mean(0),0),2),-2.5),64,-2.5)
    o=blank(2.6);b=tap(hit(5),plate(38,110,3.6,.7,.5,2.2));b/=np.abs(b).max();put(o,b,0,1);put(o,modal([41,63,88],[.25,.18,.12],[1,.8,.5],1.2),0,.35);put(o,tap(hit(1.2),plate(170,80,2.6,.3,.35,1)),0,.8);put(o,noise(.4,300,3500,ad(.4,.001,.05)),0,.4)
    for q in range(5):put(o,b,.09+.075*q,.28*.6**q);put(o,locker_bang(1),.09+.075*q,.3*.6**q)
    fx('shutter_end',limit(sat(peak(wet(o,CORR,.16,2.6).mean(0),0),1.8),-2),64,-2)
    for i in range(3):# she has seen you: an indrawn swell, a hit, and strings that slide apart
        dsp.seed(720+i);d=3.2;b0=[73.4,69.3,77.8][i];x=blank(d,True);sw=strings([b0*4,b0*4.24,b0*5.66],.42,4200)[...,::1]*env(.42,[(0,0),(.42,1)],2.5);put(x,sw,0,.6);t=T(d-.4);ent=env(d-.4,[(0,1),(.25,.75),(1.2,.35),(d-.4,0)],1.3);sl=strings([b0*2,b0*2.12,b0*4.24,b0*5.98,b0*8.5],d-.4,5200,3,[0,13,9][i])*ent;put(x,sl,.4,.8);put(x,modal([46,69,93,131],[.5,.35,.25,.15],[1,.8,.5,.3],2),.4,.28);put(x,tap(hit(2),plate(95,80,1.8,.5,.45,1.6)),.4,.5);put(x,noise(.6,600,7000,ad(.6,.002,.09)),.4,.35);fx(f'sting{i}',limit(sat(peak(wet(x,CORR,.22,d),0),1.6),-2),80,-2)
    dsp.seed(730);d=3.0;x=blank(d,True);t=T(d)# jump scare: shriek, slam, sub drop, her own laugh torn up
    g=2*np.pi*np.cumsum(np.interp(t,[0,.12,.8,d],[1,1.12,1.03,.62]))/SR
    for f in(622,659,698,1109,1175,1568,2217,2349,3136):
        for c in(0,1):x[c]+=np.sin(g*f*(1+U(-.006,.006))+2.5*np.sin(g*f*.5+U(0,6)))*U(.5,1)
    x*=env(d,[(0,0),(.004,1),(.5,.95),(1.1,.5),(d,0)],1.4)*(.8+.2*np.sign(np.sin(2*np.pi*31*t)))*.10;put(x,noise(1.2,900,9000,ad(1.2,.001,.22)),0,.55);u=T(1.8);put(x,np.sin(2*np.pi*np.cumsum(34+95*np.exp(-u/.16))/SR)*ad(1.8,.002,.5),0,.9);put(x,b[:N(1.2)],0,.5)
    l=load(OA+'laugh0.mp3');n=int(len(l)/.72);l=sat(eq(np.interp(np.arange(n)*.72,np.arange(len(l)),l),[(120,-12),(400,0),(2500,5),(7000,0)])*4,2.5);put(x,l,.05,.42);fx('scare',limit(sat(peak(wet(x,WARD,.16,d),0),2),-3),96,-3)
    for i in range(1):# salts under her nose: ringing ears and a gasp of cold air
        dsp.seed(740);d=2.6;t=T(d);x=blank(d,True);x+=np.stack([np.sin(2*np.pi*3120*t),np.sin(2*np.pi*3134*t)])*env(d,[(0,0),(.05,1),(.6,.4),(d,0)],1.6)*.07;r=strings([311,440,622],1.4,5000,3)*env(1.4,[(0,1),(1.4,0)],2);put(x,r,0,.3);put(x,noise(.5,1200,7000,env(.5,[(0,0),(.28,1),(.5,0)],1.7)),.08,.5);put(x,modal([55,82],[.2,.15],[1,.6],.9),0,.3);fx('stun',wet(x,WARD,.25,d),80)
    dsp.seed(750);d=6.5;x=blank(d,True)# out: the first warm chord of the whole night
    for fs,a,q in(([73.4,110,146.8,220],0,3.6),([98,146.8,196,246.9,293.7],2.5,4.0)):put(x,strings(fs,q,1900,4)*env(q,[(0,0),(.9,1),(q-1.4,.8),(q,0)],1.4),a,.6)
    for f,tt in((587.3,.5),(740,1.0),(880,1.5),(1174.7,2.6),(987.8,3.3),(1480,3.9)):put(x,tine(f,.9,.5),tt,.24)
    fx('win',wet(x,CORR,.30,d),96)
    dsp.seed(760);o=blank(.08);put(o,tap(hit(.4),modal([1250,2400],[.007,.004],[1,.5],.04)),0);fx('ui',o,48);o=blank(.18);put(o,tap(hit(1.4),modal([310,620,1240],[.018,.012,.007],[1,.7,.4],.1)),0);put(o,noise(.03,1800,7000,ad(.03,.0005,.006)),0,.12);fx('ui_click',o,48)
    o=blank(1.7,True);[put(o,tine(f,.5,g),tt,.3) for f,tt,g in((440,0,1),(659.3,.13,.9),(880,.26,.7))];fx('task',wet(o,WARD,.25,1.7),64)
    # distant one-shots: already far away and wet
    far=lambda x,m,d,hi=2600:eq(wet(x,CORR,m,d),[(60,-10),(120,0),(hi,0),(hi*2.2,-16),(hi*6,-40)])
    for i in range(3):
        dsp.seed(800+i);o=blank(3.2);f=U(230,340);tt=0;m=modal([f,f*2.05,f*3.3,f*4.9,f*7.1],[.22,.16,.1,.06,.03],[1,.8,.6,.3,.2],.9);g=1.
        for q in range(int(U(3,7))):put(o,tap(hit(1.6),m),tt,g);tt+=U(.16,.42);g*=U(.7,1.05)
        fx(f'pipe{i}',far(o,.7,3.8),64)
        o=blank(1.0);f=U(900,1500);u=T(.09);put(o,noise(.01,2000,8000,ad(.01,.0003,.002)),0,.25);put(o,np.sin(2*np.pi*np.cumsum(f*(1+1.1*(u/.09)**1.6))/SR)*ad(.09,.004,.022),.022,1)
        if i:put(o,np.sin(2*np.pi*np.cumsum(f*1.5*(1+.9*(u/.09)))/SR)*ad(.09,.004,.012),.10,.35)
        fx(f'drip{i}',far(o,.55,1.8,5200),56)
    for i in range(2):
        dsp.seed(820+i);o=blank(2.2)
        if i:put(o,creak(1.2,[(0,60),(.6,105),(1.2,80)],[(0,0),(.4,1),(1.2,0)],330,.05),0,.35)
        put(o,tap(hit(2.5),modal([64,97,142,215,330,520],[.12,.1,.08,.05,.03,.02],[.5,.7,1,1,.8,.6],.7)),1.15 if i else 0,1);put(o,latch(.8),1.19 if i else .04,.12);fx(f'fardoor{i}',far(o,.8,4.2,1700),64)
        d=4.2;o=creak(d,[(0,U(14,19)),(1.5,U(26,34)),(2.6,U(20,24)),(d,12)],[(0,0),(.8,.8),(1.8,1),(3,.6),(d,0)],U(95,130),.22,.12);o+=.5*creak(d,[(0,31),(2,44),(d,36)],[(0,0),(1.4,.7),(2.6,.2),(3.3,.5),(d,0)],U(240,290),.14,.08);fx(f'groan{i}',far(o,.8,5.6,1900),64)
    dsp.seed(850);o=blank(4.0);tt=.1
    while tt<3.4:q=U(.10,.16);f=U(620,700);put(o,creak(q,[(0,f*.9),(q/2,f*1.15),(q,f)],[(0,0),(q*.4,1),(q,0)],1500,.025,.015),tt,.7*np.sin(np.pi*tt/3.5));tt+=.46+U(-.02,.02)
    for q in np.arange(.1,3.5,.115):put(o,tap(hit(2),plate(240,20,2,.05,.4,.15)),q+U(0,.02),.14*np.sin(np.pi*q/3.5))
    o+=noise(4.0,90,420,env(4.0,[(0,0),(1.7,1),(4,0)]))*.25;fx('trolley',far(o,.7,5.2,3000),64)
    dsp.seed(860);x=blank(8.6);# a worn music box, my own tune, slowing as the spring runs down
    tt=0;s=.27
    for f,l in((74,1),(77,1),(81,2),(79,1),(77,1),(76,2),(74,1),(76,1),(77,1),(69,1),(73,3),(74,1),(70,1),(69,4)):
        put(x,tine(440*2**((f-69+12)/12)*(1+U(-.006,.004)),.45,U(.6,1)),tt,.4);put(x,noise(.006,1500,6000,ad(.006,.0003,.002)),tt,.15);tt+=l*s;s*=1.035
    fx('musicbox',eq(wet(x,CORR,.6,9.2),[(200,-14),(500,0),(3500,0),(8000,-18)]),64)
    fx('ir_ward',WARD,96,-1);fx('ir_corridor',CORR,96,-1);print('FX DONE')
def loop(n,x,k,lufs,sub='loops',sr=SR):
    """store a circular sound with .15 s of itself wrapped round each end, so the mp3 gap falls outside the loop"""
    x=level(x,lufs,-2);q=N(.15);save(np.concatenate([x[...,-q:],x,x[...,:q]],-1),WK+f'{sub}/{n}.mp3',k,sr);json.dump(x.shape[-1]/SR,open(WK+f'{sub}/{n}.json','w'))
def cn(d,lo,hi,o=24):return bp(white(d),lo,hi,o,True)
def slow(d,a,b,k=5):
    t=T(d);o=sum(np.sin(2*np.pi*q*t/d+U(0,6.28))/q**.5 for q in range(1,k));o=(o-o.min())/(o.max()-o.min());return a+(b-a)*o
def cput(o,x,t,g=1):
    n=o.shape[-1];i=N(t)%n
    while x.shape[-1]:k=min(n-i,x.shape[-1]);o[...,i:i+k]+=x[...,:k]*g;x=x[...,k:];i=0
if A or 'loops' in WHAT:
    dsp.seed(920);o=blank(14.0);tt=.05# you, winded: six uneven breaths through a real mouth shape
    for i in range(6):q=U(.52,.66);cput(o,people.breath(q,True,0,.84,921+i),tt,.7);tt+=q+U(.04,.10);q=U(.72,.95);cput(o,people.breath(q,False,0,.80,931+i),tt,.9);tt+=q+U(.08,.22)
    o=o[:N(tt)];loop('breath',o,56,-22)
    # chase: D minor-second grind over the game music, 140 bpm, 8 bars
    dsp.seed(950);bt=60/140;d=32*bt;x=blank(d,True);t=T(d);drum=lambda f,q,n:(lambda u:np.sin(2*np.pi*np.cumsum(f*(1+1.4*np.exp(-u/.02)))/SR)*ad(.6,.002,q)+n*noise(.6,150,2500,ad(.6,.001,.03)))(T(.6))
    lo,hi=drum(46,.20,.5),drum(88,.11,.6)
    for b in range(8):
        for q,k,g in((0,lo,1),(.75,lo,.6),(1.5,hi,.45),(2,lo,.9),(2.75,hi,.5),(3,hi,.65),(3.5,hi,.55))+(((3.75,hi,.6),) if b%2 else ()):cput(x,np.stack([k,k]),(b*4+q)*bt,g*.45)
        f=73.42*[1,1,1.0595,1,1,1,1.0595,.9439][b]
        for q in range(8):s=strings([f*2,f*2*1.0595 if q in(3,6) else f*4],bt*.5,2600,2)*env(bt*.5,[(0,0),(.008,1),(.12,.45),(bt*.5,0)],1.3);cput(x,s,(b*4+q*.5)*bt,.42*(1.25 if q%4==0 else .9))
    r=blank(d,True)
    for c in(0,1):
        for f in(587.3,622.3,880,932.3):q=round(f*(1+U(-.002,.002))*d)/d;r[c]+=sum(np.sin(2*np.pi*q*k*t+U(0,6))/k**1.2 for k in(1,2,3,4,5))
    x+=r*.022*np.interp(t,[0,d*.48,d*.5,d*.97,d],[.15,1,.2,1,.15])*(.6+.4*np.sin(2*np.pi*round(11*d)/d*t))
    for k in range(4):cput(x,tap(hit(.6),plate(420,50,1.7,.5,.2,1.2)),(k*8+7)*bt,.3)
    loop('chase',sat(cconv(x,CORR*.22)+x,1.1),96,-17,'music');print('LOOPS DONE')
if A or 'voice' in WHAT:
    people.voices(lambda n,x,k=48,m=None:(save(x,WK+f'voice/{n}.mp3',k),m and json.dump(m,open(WK+f'voice/{n}.json','w'))));print('VOICE DONE')
if A or 'pack' in WHAT:
    os.makedirs(OUT,exist_ok=True)
    def pak(n,fs,extra):
        ix={};b=b''
        for f in fs:k=os.path.basename(f)[:-4];q=open(f,'rb').read();ix[k]=[len(b),len(q)]+([json.load(open(f[:-4]+'.json'))] if extra and os.path.exists(f[:-4]+'.json') else []);b+=q
        h=json.dumps(ix,separators=(',',':')).encode();open(OUT+n,'wb').write(struct.pack('<I',len(h))+h+b);print(n,len(ix),'sounds',(len(b)+4+len(h))//1024,'KB')
    dup={os.path.basename(p) for p in glob.glob(WK+'fx/*.mp3')+glob.glob(WK+'loops/*.mp3')}&{os.path.basename(p) for p in glob.glob(WK+'voice/*.mp3')};assert not dup,('two sounds share a name',dup)
    pak('fx.pak',sorted(glob.glob(WK+'fx/*.mp3'))+sorted(glob.glob(WK+'loops/*.mp3')),1);pak('voice.pak',sorted(glob.glob(WK+'voice/*.mp3')),1)
    for m in('chase',):open(OUT+m+'.mp3','wb').write(open(WK+f'music/{m}.mp3','rb').read());print(m,os.path.getsize(OUT+m+'.mp3')//1024,'KB loop',json.load(open(WK+f'music/{m}.json')))
