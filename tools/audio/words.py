# Her lines, and where each word starts. Used to choose where her voice may drop.
import numpy as np
from dsp import *
TEXT=dict(patrol=['Lights out, children. Lights out.','Who has been out of bed?','Hush now. Sister Agnes is on her rounds.','I can smell you, dear. Soap and fear.','Time for your medicine.','Ward thirteen never sleeps.','Such a long night. Such a long, long night.','Mother always said, never leave a bed unmade.'],
spot=['Out of bed again, are we?','There you are, dear.','No visitors after midnight.','Hold still. It is only a little pinch.','I see you, sweetheart.','Back to bed. Now.'],
chase=['Do not run in my corridors!','Come back to bed!','You will catch your death out here!','Naughty, naughty.','Running only makes it hurt more.','I have all night, dear.'],
lost=['Where did you go, sweetheart?','Hide and seek, is it? I love hide and seek.','I will find you. I always do.','You cannot hide in my hospital.'],
search=['Come out, come out.','I hear your little heart.','Are you under the bed again?','Do not make me look for you.'],
check=['Are you hiding, sweetheart?','Let us see what is in here.'],lockers=['Into the lockers, is it? One. By. One.','I saw that. Which door, dear?','Knock knock.'],
empty=['Not this one.','Empty. Hmm.','Peekaboo... no.'],stun=['Ah! What... where am I?','Ugh! That smell! Who did that?','Oh... oh, my head. Why am I up?','Ammonia! You wicked, wicked child!'],
caught=['There you are.','Lights out, dear.','Time for your injection.'],power=['Who turned the lights on? It is past lights-out!'],key=['Who has been in my office?!','That is mine. Give it back!'])
def starts(x,text):
    """word starts in seconds: the quiet dips in the recording that best fit the spelling, longer dips at punctuation. First entry = start of speech, last = end"""
    h=110;e=np.convolve(x**2,np.hanning(1100)/550,'same')[::h];e=10*np.log10(e+1e-9);pk=np.sort(e)[-60:].mean();e=np.maximum(e-pk,-60);k=np.nonzero(e>-27)[0];a,b=k[0],k[-1];W=text.replace('-',' ').split();n=len(W);tm=lambda i:i*h/SR
    if n<2:return [tm(a),tm(b)]
    vow=lambda w:max(1,sum(c in 'aeiouy' and (i==0 or w[i-1] not in 'aeiouy') for i,c in enumerate(w.lower().rstrip('e.,!?'))));L=np.array([.35+.10*len(w.strip('.,!?'))+.45*vow(w) for w in W]);P=np.array([1.0 if w[-1] in '.!?' else .5 if w[-1]==',' else 0 for w in W])
    w_=9;C=[]
    for i in range(a+12,b-10):
        if e[i]==e[max(a,i-w_):i+w_+1].min():
            dp=min(e[max(a,i-50):i].max(),e[i:i+50].max())-e[i];
            j=i
            while j<b and e[j]<=e[i]+2:j+=1
            u=i;v=i
            while u>a and e[u-1]<-21:u-=1
            while v<b and e[v+1]<-21:v+=1
            q=(v-u)*h/SR if e[i]<-21 else 0;c=v-3 if q>.05 else i
            if C and C[-1][0]==c:
                if dp>C[-1][1]:C[-1]=(c,dp,q)
            else:C.append((c,dp,q))
    if len(C)<n-1:return None
    tot=np.concatenate([[0],np.cumsum(L+P*.7)]);x_=lambda j:a+(b-a)*tot[j]/(L.sum()+(P*.7)[:-1].sum());m=len(C);D=np.full((n,m),1e9);B=np.zeros((n,m),int);sc=(b-a)/n
    for j in range(1,n):
        for i in range(m):
            c,dp,wd=C[i];cost=.7*abs(c-x_(j))/sc-.07*min(dp,24)-(5.5*min(wd,.45)/.2-2.2)*(0 if P[j-1]==0 else .12 if P[j-1]<1 else 1)+(4*max(0,wd-.09)/.1 if P[j-1]==0 else 0)
            cost+=1.3*abs((b-c)/sc-L[-1]*n/(L.sum()+P.sum()*.7)) if j==n-1 else 0
            if j==1:D[j,i]=cost+(.8*abs((c-a)/sc-(L[0]+P[0]*.7)*n/(L.sum()+P.sum()*.7)));continue
            for q in range(i):
                g=(c-C[q][0])/sc;v=D[j-1,q]+cost+.8*abs(g-(L[j-1]+P[j-1]*.7)*n/(L.sum()+P.sum()*.7))
                if v<D[j,i]:D[j,i]=v;B[j,i]=q
    i=int(D[n-1].argmin());o=[]
    for j in range(n-1,0,-1):o.append(tm(C[i][0]));i=B[j,i]
    return [tm(a)]+o[::-1]+[tm(b)]
