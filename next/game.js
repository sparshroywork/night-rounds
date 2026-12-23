// Night Rounds 2.0 test build. Level, light and nurse are made in Blender (see README); units are metres.
import * as T from './lib/three.nr.js';
const $=i=>document.getElementById(i),B=document.body,Q=new URLSearchParams(location.search);
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),mix=(a,b,k)=>a+(b-a)*k,damp=(a,b,l,dt)=>mix(a,b,1-Math.exp(-l*dt)),rnd=(a,b)=>a+Math.random()*(b-a),pick=a=>a[Math.random()*a.length|0],shuf=a=>{a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};
const angd=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a));
const TOUCH=matchMedia('(pointer:coarse)').matches||Q.has('touch');
const H=3.4;
let L,scene,cam,ren,comp,bloom,mode='menu',G={},P={},N={},time=0;

/* ================================================================== sound */
const A={on:true,live:new Set()};
// graph: ambience + music > dk (ducked under the voice) ; her steps and breath > np > nl (walls) ; her voice > vc > vl > vp ; all > m (mute) > compressor > limiter
const quiet=f=>{try{const r=f();r&&r.catch&&r.catch(()=>{})}catch(_){}};
const at3=(p,x,y,z)=>{if(p.positionX){p.positionX.value=x;p.positionY.value=y;p.positionZ.value=z}else p.setPosition(x,y,z)};
const to=(p,v,k=.08)=>p.setTargetAtTime(v,A.x.currentTime,k);
function pan(x,y,z,ref,roll,flat){const p=A.x.createPanner();p.panningModel=TOUCH||flat?'equalpower':'HRTF';p.refDistance=ref;p.rolloffFactor=roll;at3(p,x,y,z);return p}
// one-shots: kept in a list so a restart can stop them, unplugged when they finish
function once(s,ns,t=0,end){A.live.add(s);s.onended=()=>{A.live.delete(s);s.disconnect();for(const n of ns)n.disconnect()};s.start(t,s.buffer?Math.random()*(s.loop?1.5:0):undefined);if(end)s.stop(end);return s}
function hushAll(){for(const s of A.live)quiet(()=>s.stop());A.vs=A.lg=null;A.vEnd=0;A.ev=5;A.st='';A.ho=false;A.scr=0}
function audio(){if(A.x){quiet(()=>A.x.resume());hushAll();return}const C=window.AudioContext||window.webkitAudioContext;if(!C)return;let x;try{wire(x=new C())}catch(er){console.warn('No sound:',er);A.x=A.m=null;x&&quiet(()=>x.close())}}
function wire(x){A.x=x;const G1=(v,o)=>{const g=x.createGain();g.gain.value=v;o&&g.connect(o);return g},LP=(f,o,t='lowpass',q=.5)=>{const b=x.createBiquadFilter();b.type=t;b.frequency.value=f;b.Q.value=q;o&&b.connect(o);return b};
 // master: gentle compressor, then a curve that is straight up to .6 and can never pass .93
 const lim=x.createWaveShaper(),cv=new Float32Array(8193);for(let i=0;i<8193;i++){const v=(i/4096-1)*4,m=Math.abs(v);cv[i]=Math.sign(v)*(m<.6?m:.6+.33*Math.tanh((m-.6)/.33))}lim.curve=cv;lim.connect(x.destination);
 const c=x.createDynamicsCompressor();c.threshold.value=-14;c.ratio.value=3;c.knee.value=10;c.attack.value=.004;c.release.value=.2;c.connect(G1(.25,lim));
 A.m=G1(A.on?.9:0,c);A.dk=G1(1,A.m);A.b={};A.vEnd=0;A.ev=5;
 // the building: a made-up impulse, dull and about a second and a half long
 const rl=TOUCH?1:1.7,ir=x.createBuffer(2,x.sampleRate*rl|0,x.sampleRate);for(let k=0;k<2;k++){const d=ir.getChannelData(k);let y=0;for(let i=0;i<d.length;i++){const t=i/x.sampleRate,a=mix(.55,.06,Math.min(1,t*1.4));y+=(Math.random()*2-1-y)*a;d[i]=t<.011?0:y*Math.exp(-t*4.4/rl)*(1+(Math.random()<.004&&t<.09?5:0))}}
 const cn=x.createConvolver();cn.buffer=ir;A.rv=G1(1,A.m);cn.connect(A.rv);A.wet=G1(1,cn);A.fx=G1(1,A.m);A.fx.connect(G1(.3,A.wet));
 // noise, and a deep rumble that loops without a seam
 const n=x.createBuffer(1,x.sampleRate*2,x.sampleRate),d=n.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;A.noise=n;
 const len=x.sampleRate*7|0,fd=x.sampleRate|0,rb=x.createBuffer(1,len,x.sampleRate),r=rb.getChannelData(0),w=new Float32Array(len+fd);let y=0;for(let i=0;i<w.length;i++)w[i]=y=y*.985+(Math.random()*2-1)*.075;for(let i=0;i<len;i++){const k=i/fd;r[i]=k<1?w[i]*Math.sqrt(k)+w[len+i]*Math.sqrt(1-k):w[i]}
 const loop=(b,o,rt=1)=>{const s=x.createBufferSource();s.buffer=b;s.loop=true;s.playbackRate.value=rt;s.connect(o);s.start();return s};
 // ward: close, soft, a little air. corridor: a long pipe that hums
 A.aw=G1(0,A.dk);A.ac=G1(0,A.dk);const rm=LP(260,G1(.035,A.aw));loop(rb,rm);loop(n,LP(1900,G1(.0045,A.aw),'bandpass',.4));
 const pipe=G1(1,A.ac);loop(rb,LP(118,G1(.075,pipe),'bandpass',3),.8);loop(rb,LP(236,G1(.14,pipe),'bandpass',7),1.1);loop(rb,LP(415,G1(.16,pipe),'bandpass',9));loop(n,LP(700,G1(.005,pipe),'bandpass',.5));A.ac.connect(G1(.4,A.wet));
 for(const[f,v]of[[50,.006],[100,.004],[150,.0016]]){const o=x.createOscillator();o.frequency.value=f;o.connect(G1(v,A.ac));o.start()}
 // the failing tube: buzz follows the light
 const tp=pan(8.5,2.9,1.6,1.1,1.5);A.tl=LP(9000,A.dk);tp.connect(A.tl);A.tp=tp;A.tb=G1(0,tp);const bz=x.createOscillator(),bs=x.createWaveShaper();bz.type='sawtooth';bz.frequency.value=100;bs.curve=new Float32Array([-1,-.2,0,.1,1]);bz.connect(bs);bs.connect(LP(1500,G1(.5,A.tb),'bandpass',.6));bs.connect(LP(3600,G1(.35,A.tb),'bandpass',2));bz.start();A.fk=1;
 // wall clock: two seconds of tick and tock in one loop
 const cb=x.createBuffer(1,x.sampleRate*2,x.sampleRate),q=cb.getChannelData(0);for(const[t,f]of[[0,2300],[1,1750]])for(let i=0,o=t*x.sampleRate|0;i<x.sampleRate*.06;i++){const u=i/x.sampleRate;q[o+i]=(Math.sin(6.283*f*u)*.5+Math.sin(6.283*f*2.63*u)*.3+(Math.random()-.5)*.8*Math.exp(-u*700))*Math.exp(-u*120)+Math.sin(6.283*310*u)*.35*Math.exp(-u*70)}
 const cp=pan(6.6,2.5,-.15,1.3,1.5,1);cp.connect(A.dk);loop(cb,G1(.11,cp));
 // Sister Agnes. np carries steps, keys and breath, vp her voice; both go dull behind walls
 A.nl=LP(16000,A.m);A.nl.connect(G1(.55,A.wet));A.np=pan(17.6,1.4,1.6,1.6,1.25);A.np.connect(A.nl);
 A.vl=LP(16000,A.m);A.vl.connect(G1(.3,A.wet));A.vp=pan(17.6,1.5,1.6,3.5,.38);A.vp.connect(A.vl);
 const vc=x.createDynamicsCompressor();vc.threshold.value=-22;vc.ratio.value=4;vc.attack.value=.004;vc.release.value=.15;vc.connect(G1(.62,A.vp));A.vi=G1(1,vc);
 // breath: a throat (two bands) and a wet rattle under it
 A.br=G1(0,A.np);A.bf=LP(620,G1(1.5,A.br),'bandpass',1.6);A.bg=LP(1700,G1(.7,A.br),'bandpass',2.2);loop(n,A.bf);loop(n,A.bg,.83);
 A.ra=G1(0,A.np);const am=G1(0,LP(520,A.ra,'bandpass',1.1)),lf=x.createOscillator();lf.type='sawtooth';lf.frequency.value=27;lf.connect(am.gain);lf.start();loop(n,am,.6);A.lf=lf;A.bp=0;A.bk=.27;
 const load=(k,u)=>fetch(u).then(r=>{if(!r.ok)throw 0;return r.arrayBuffer()}).then(b=>new Promise((s,f)=>quiet(()=>{const q=x.decodeAudioData(b,s,f);return q&&q.catch(f)}))).then(b=>{A.b[k]=b;b.lv=1;if(VO[k]||k.startsWith('laugh')){// bring every line to the same loudness, counting only the parts where she speaks
   const d=b.getChannelData(0);let e=0,c=0;for(let i=0;i<d.length;i+=3){const v=d[i]*d[i];if(v>.0009){e+=v;c++}}b.lv=c?clamp(.2/Math.sqrt(e/c),.4,2):1}
  if(k==='music'){A.mg=G1(0,A.dk);loop(b,A.mg)}}).catch(()=>{});
 const a='../assets/audio/';load('music',a+'music_game.mp3');for(const k of['drawer_open','drawer_close','step1','step2','step3','step4','step5','step6','laugh0','laugh3','laugh7'])load(k,a+k+'.mp3');
 for(const v of Object.keys(VO))load(v,'../assets/voice/'+v+'.mp3');
 document.addEventListener('visibilitychange',()=>{if(document.hidden)quiet(()=>x.suspend());else if(mode!=='pause')quiet(()=>x.resume())})}
function play(k,v=1,r=1,pos){if(!A.x||!A.b||!A.b[k])return;const x=A.x,b=A.b[k],s=x.createBufferSource(),g=x.createGain(),ns=[g];s.buffer=b;s.playbackRate.value=r;g.gain.value=v;s.connect(g);
 if(pos===N&&!k.startsWith('step')){// her voice: one line at a time. The first words after a catch wait for the scream
  g.gain.value=v*b.lv;g.connect(A.vi);const o=A.vs,w=k==='caught0'?.95:0;if(o&&A.live.has(o.s)){o.g.gain.setTargetAtTime(0,x.currentTime,.04);quiet(()=>o.s.stop(x.currentTime+.25))}A.vs={s,g};A.vEnd=x.currentTime+w+b.duration/r-.25;return once(s,ns,x.currentTime+w)}
 if(pos===N){// slippers: a dull heel and a dragged sole
  const f=x.createBiquadFilter();f.type='lowpass';f.frequency.value=N.st==='hunt'?5200:2400;g.gain.value=v*1.15;g.connect(f);f.connect(A.np);ns.push(f);if(N.st!=='hunt')hiss(.05,.24,2100,v*.22,.8,A.np)}
 else if(pos){const p=pan(pos.x,1,pos.z,1.5,1);g.connect(p);p.connect(A.fx);ns.push(p)}else g.connect(A.fx);
 return once(s,ns)}
function tone(f,t,d,v,type='sine',out){const x=A.x;if(!x)return;if(type==='square'&&d<.06)return click(f,v);const o=x.createOscillator(),g=x.createGain(),w=x.currentTime+t;o.type=type;o.frequency.value=f;g.gain.setValueAtTime(0,w);g.gain.linearRampToValueAtTime(v,w+.006);g.gain.exponentialRampToValueAtTime(.0004,w+d);o.connect(g);g.connect(out||A.fx);once(o,[g],w,w+d+.05)}
function hiss(t,d,f,v,q=1,out){const x=A.x;if(!x)return;const s=x.createBufferSource(),b=x.createBiquadFilter(),g=x.createGain(),w=x.currentTime+t;s.buffer=A.noise;s.loop=true;b.type='bandpass';b.frequency.value=f;b.Q.value=q;v*=2.2;g.gain.setValueAtTime(0,w);g.gain.linearRampToValueAtTime(v,w+d*.3);g.gain.linearRampToValueAtTime(0,w+d);s.connect(b);b.connect(g);g.connect(out||A.fx);once(s,[b,g],w,w+d+.05)}
// a switch: two small snaps, in and out
function click(f,v){for(const[t,k]of[[0,1],[.055,.6]]){hiss(t,.012,f*1.7,v*2*k,.7);tone(f*.52,t,.03,v*.45*k,'triangle');tone(210,t,.045,v*.5*k,'triangle')}}
// a brass hand bell shaken in the corridor
const bellSnd=()=>{const x=A.x;if(!x)return;const p=pan(9.5,1.6,1.4,7,.45);p.connect(A.m);p.connect(A.wet);const s=x.createConstantSource?x.createConstantSource():x.createOscillator();const z=x.createGain();z.gain.value=0;s.connect(z);z.connect(p);once(s,[z,p],x.currentTime,x.currentTime+4);
 for(let i=0;i<9;i++){const w=i*.165+(i%2)*.012,k=.85+Math.random()*.3;hiss(w,.02,4200,.12*k,.7,p);for(const[m,v,d]of[[.5,.035,1.1],[1,.11,1.3],[1.007,.05,1.2],[2.01,.07,.8],[2.98,.05,.5],[4.2,.035,.3]])tone((i%2?1168:1180)*m,w,d,v*k,'sine',p)}};
const thud=(f=70,v=.5)=>{tone(f,0,.28,v,'triangle');tone(f*2.1,0,.12,v*.35);hiss(0,.09,260,v*.5)};
const heart=v=>{for(const[t,k,f]of[[0,1,54],[.19,.7,47]]){tone(f,t,.17,.5*v*k,'triangle',A.m);tone(f*2.1,t,.1,.3*v*k,'sine',A.m);hiss(t,.05,150,.12*v*k,1,A.m)}};
const breathIn=()=>{hiss(0,.42,1500,.16,1.1,A.m);hiss(.05,.4,2600,.07,1.4,A.m)},breathOut=v=>{hiss(0,.7,850,v,1,A.m);hiss(0,.5,1900,v*.4,1.5,A.m)};
const gasp=()=>{hiss(0,.32,1900,.42,1.6,A.m);tone(330,.03,.26,.05,'sawtooth',A.m);hiss(.42,.5,800,.26,1,A.m);hiss(1,.3,1600,.2,1.5,A.m);hiss(1.36,.55,780,.16,1,A.m)};
// caught: a slam, a torn string chord that bends up, and air
function scare(){const x=A.x;if(!x)return;const w=x.currentTime,g=x.createGain(),h=x.createBiquadFilter();h.type='highpass';h.frequency.value=240;g.gain.setValueAtTime(0,w);g.gain.linearRampToValueAtTime(.15,w+.012);g.gain.setValueAtTime(.15,w+.5);g.gain.exponentialRampToValueAtTime(.001,w+1.35);h.connect(g);g.connect(A.m);g.connect(A.wet);let k=6;
 for(const f of[587,622,881,932,1319,1397]){const o=x.createOscillator();o.type='sawtooth';o.frequency.setValueAtTime(f*.8,w);o.frequency.exponentialRampToValueAtTime(f*1.03,w+.07);o.frequency.linearRampToValueAtTime(f*1.1,w+1.3);o.connect(h);once(o,--k?[]:[h,g],w,w+1.4)}
 hiss(0,.3,1800,.5,.5,A.m);tone(62,0,.9,.8,'triangle',A.m);tone(41,0,1.1,.6,'sine',A.m);tone(128,0,.25,.5,'triangle',A.m);A.scr=1.3}
// something else in the building, somewhere far off
function far(){if(!A.x)return;const a=rnd(0,6.283),r=rnd(6,11),p=pan(P.x+Math.sin(a)*r,rnd(.5,3.2),P.z+Math.cos(a)*r,5,.5),k=A.last=pick((A.rm==='corridor'?['pipe','knock','groan','drip']:['pipe','creak','knock','groan']).filter(q=>q!==A.last));p.connect(A.dk);p.connect(A.wet);
 const x=A.x,z=x.createBufferSource();z.buffer=A.noise;z.loop=true;const mu=x.createGain();mu.gain.value=0;z.connect(mu);mu.connect(p);once(z,[mu,p],x.currentTime,x.currentTime+6);
 if(k==='pipe'){let t=0;const f=rnd(170,300);for(let i=0,n=1+Math.random()*4|0;i<n;i++,t+=rnd(.18,.75)){const v=rnd(.05,.11);for(const[m,q,d]of[[1,1,.5],[2.76,.6,.35],[5.4,.3,.2]])tone(f*m,t,d,v*q,'sine',p);hiss(t,.03,900,v*.6,1,p)}}
 else if(k==='knock'){let t=0;for(let i=0,n=pick([1,2,3,3]);i<n;i++,t+=rnd(.36,.5)){tone(92,t,.2,.3,'triangle',p);tone(181,t,.1,.14,'sine',p);hiss(t,.06,300,.16,1,p)}}
 else if(k==='drip'){for(let i=0;i<3;i++)tone(rnd(900,1300),i*rnd(.8,1.1),.09,.09,'sine',p)}
 else{const o=x.createOscillator(),f=x.createBiquadFilter(),g=x.createGain(),w=x.currentTime,d=k==='creak'?rnd(.7,1.5):rnd(2.4,3.8),f0=k==='creak'?rnd(24,42):rnd(58,76);o.type='sawtooth';o.frequency.setValueAtTime(f0,w);o.frequency.linearRampToValueAtTime(f0*rnd(1.2,1.6),w+d*.6);o.frequency.linearRampToValueAtTime(f0*.9,w+d);f.type='bandpass';f.frequency.value=k==='creak'?rnd(700,1100):rnd(200,300);f.Q.value=k==='creak'?5:4;g.gain.setValueAtTime(0,w);g.gain.linearRampToValueAtTime(k==='creak'?.8:.28,w+d*.4);g.gain.linearRampToValueAtTime(0,w+d);o.connect(f);f.connect(g);g.connect(p);once(o,[f,g],w,w+d+.05)}}
// Brahms, Wiegenlied. [note, quarter-beat]
const LUL=[[64,0],[64,.5],[67,1],[64,2.5],[64,3],[67,4],[64,6],[67,6.5],[72,7],[71,8],[69,9.5],[69,10],[67,11],[62,12],[64,12.5],[65,13],[62,14],[62,15],[64,15.5],[65,16],[62,18],[65,18.5],[71,19],[69,19.5],[67,20],[71,21],[72,22]];
function hushLul(){const g=A.lg;if(!g)return;A.lg=null;g.g.gain.setTargetAtTime(0,A.x.currentTime,.12);for(const s of g.s)quiet(()=>s.stop(A.x.currentTime+.7))}
function lullaby(pos){const x=A.x;if(!x)return;hushLul();const p=pan(pos.x,.3,pos.z,2.2,1),g=x.createGain();g.connect(p);p.connect(A.dk);p.connect(A.wet);const was=new Set(A.live);let last=0;
 for(let i=0;i<5;i++)hiss(i*.09,.03,2600+i*150,.12,2,g);// winding the key
 for(const[n,b]of LUL){const f=440*2**((n+12-69)/12)*(1+rnd(-.0015,.0015)),t=.6+b*.55+(b/22)**4*.7,v=rnd(.85,1.1);last=t;tone(f,t,1.5,.17*v,'sine',g);tone(f*2.01,t,.7,.045*v,'sine',g);tone(f*5.4,t,.09,.04*v,'sine',g)}
 const s=x.createBufferSource(),z=x.createGain();z.gain.value=0;s.buffer=A.noise;s.loop=true;s.connect(z);z.connect(g);once(s,[z,g,p],x.currentTime,x.currentTime+last+2);A.lg={g,s:[...A.live].filter(q=>!was.has(q))}}
// recorded lines from the live game
const VO={patrol0:'Lights out, children. Lights out.',patrol1:'Who has been out of bed?',patrol2:'Hush now. Sister Agnes is on her rounds.',patrol6:'Such a long night. Such a long, long night.',spot0:'Out of bed again, are we?',spot5:'Back to bed. Now.',chase0:'Do not run in my corridors!',chase1:'Come back to bed!',chase3:'Naughty, naughty.',chase5:'I have all night, dear.',lost0:'Where did you go, sweetheart?',lost2:'I will find you. I always do.',search0:'Come out, come out.',search1:'I hear your little heart.',check0:'Are you hiding, sweetheart?',empty0:'Not this one.',caught0:'There you are.',caught1:'Lights out, dear.'};
let subT=0,voT=0;
function say(k,force){if(!force&&time<voT)return;voT=time+5;$('sub').textContent='“'+VO[k]+'”';$('sub').style.opacity=1;subT=Math.max(2.6,VO[k].length*.08);play(k,1,1,N)}
let msgT=0;function msg(a,b='',t=4.5){$('msg').children[0].textContent=a;$('msg').children[1].textContent=b;$('msg').style.opacity=1;msgT=t}

/* ================================================================== picture */
const U={uFlick:{value:1},uEnvK:{value:.9},uFill:{value:new T.Vector3()}};
let quality=1,autoQ=true;
const PATCH={
 map:['','','uniform sampler2D uLA,uLB;varying vec2 vLU;','vec3 a_=texture2D(uLA,vLU).rgb,b_=texture2D(uLB,vLU).rgb;vec3 bk=(a_*a_*SA+b_*b_*SB*uFlick);'],
 vtx:['attribute vec4 aLight;varying vec4 vLt;varying float vWz;','vLt=aLight;vWz=(modelMatrix*vec4(position,1.)).z;','varying vec4 vLt;varying float vWz;','vec3 bk=vLt.rgb*vLt.rgb*SA+vLt.a*vLt.a*SB*uFlick*(vWz>3.1?vec3(1.7,.95,.42):vec3(.8,1.1,.95));'],
 probe:['','','uniform vec3 uPA,uPB;','vec3 bk=(uPA+uPB*uFlick)*1.5;']};
function patch(m,kind,extra={}){const[pv,bv,pf,lf]=PATCH[kind];
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,U,extra);
  const c=t=>t.replaceAll('SA',L.scale.A.toFixed(2)).replaceAll('SB',L.scale.B.toFixed(2));
  s.vertexShader=(kind==='map'?'attribute vec2 uv1;varying vec2 vLU;':pv)+'\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+(kind==='map'?'vLU=uv1;':bv));
  s.fragmentShader='uniform float uFlick,uEnvK;uniform vec3 uFill;'+pf+'\n'+s.fragmentShader.replace('#include <lights_fragment_maps>',c(lf)+`
   bk+=uFill;irradiance+=bk*PI;
   #if defined(USE_ENVMAP)&&defined(RE_IndirectSpecular)
    radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*min(dot(bk,vec3(.5))*6.*uEnvK+.05,1.6);
   #endif`)};
 m.customProgramCacheKey=()=>'nr-'+kind;return m}
const glowTex=(()=>{const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.18,'rgba(255,255,255,.42)');r.addColorStop(.5,'rgba(255,255,255,.09)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128);return new T.CanvasTexture(c)})();
function glow(x,y,z,s,c,o=.6){const m=new T.Sprite(new T.SpriteMaterial({map:glowTex,color:c,blending:T.AdditiveBlending,depthWrite:false,transparent:true,opacity:o}));m.position.set(x,y,z);m.scale.setScalar(s);scene.add(m);return m}
function emis(geo,c,k,x,y,z){const m=new T.Mesh(geo,new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k)}));m.position.set(x,y,z);scene.add(m);return m}

const chartTex=()=>{const c=document.createElement('canvas');c.width=192;c.height=256;const g=c.getContext('2d');g.fillStyle='#b9ae90';g.fillRect(0,0,192,256);g.fillStyle='#4a3b2c';g.fillRect(58,4,76,14);g.fillStyle='#3a342a';g.font='700 15px Georgia,serif';g.textAlign='center';g.fillText('St. Brigid\u2019s',96,40);g.fillRect(20,48,152,2);g.strokeStyle='#8c8470';g.lineWidth=1;for(let y=70;y<150;y+=16){g.beginPath();g.moveTo(20,y);g.lineTo(172,y);g.stroke()}
 g.strokeStyle='#27324f';g.lineWidth=2;for(let y=66;y<146;y+=16){g.beginPath();g.moveTo(24,y);for(let x=24;x<rnd(80,160);x+=5)g.lineTo(x,y-rnd(0,8));g.stroke()}g.strokeStyle='#a89f88';g.strokeRect(20,162,152,76);for(let x=20;x<172;x+=19){g.beginPath();g.moveTo(x,162);g.lineTo(x,238);g.stroke()}g.strokeStyle='#8a2a22';g.beginPath();g.moveTo(22,200);for(let x=32;x<170;x+=12)g.lineTo(x,200+rnd(-26,26));g.stroke();const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return t};
const NOSH=/^(floor|ceil|paper|exitsign|bulb|tube)$|glass|fluorescent|clock|sconce|caged|binder|bleach|_rust|_paper|medical|extinguisher|_flame/;
async function build(){
 const man=new T.LoadingManager();let done=0,total=1;man.onProgress=(u,l,t)=>{done=l;total=t;$('play').textContent='Loading '+Math.min(99,Math.round(l/Math.max(t,24)*100))+'%'};
 const tl=new T.TextureLoader(man),gl=new T.GLTFLoader(man);gl.setMeshoptDecoder(T.MeshoptDecoder);
 const tex=(f,o={})=>new Promise((s,r)=>tl.load('assets/'+f,t=>{t.flipY=o.flip??false;if(o.srgb)t.colorSpace=T.SRGBColorSpace;if(o.rep)t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=o.an||1;s(t)},undefined,r));
 ren=new T.WebGLRenderer({canvas:$('c'),antialias:true,powerPreference:'high-performance'});ren.toneMapping=T.AgXToneMapping;ren.toneMappingExposure=2.7;ren.shadowMap.enabled=true;ren.shadowMap.type=T.PCFShadowMap;
 scene=new T.Scene();scene.background=new T.Color(0x010203);scene.fog=new T.FogExp2(0x04080a,.028);cam=new T.PerspectiveCamera(70,1,.04,45);cam.rotation.order='YXZ';scene.add(cam);
 const SH=['floor','tile','paint','ceil','raw','trim'];
 const[lj,lev,nur,la,lb,nd,nn,...st]=await Promise.all([fetch('assets/level.json').then(r=>r.json()),gl.loadAsync('assets/level.glb'),gl.loadAsync('assets/nurse.glb'),tex('light_a.webp'),tex('light_b.webp'),tex('nurse_d.webp',{srgb:1,an:4}),tex('nurse_n.jpg'),
  ...SH.flatMap(n=>[tex('t_'+n+'_d.webp',{srgb:1,rep:1,an:8}),tex('t_'+n+'_n.webp',{rep:1,an:4}),tex('t_'+n+'_r.webp',{rep:1,an:4})])]);
 L=lj;const root=lev.scene;root.updateMatrixWorld(true);scene.add(root);const seen=new Map();
 root.traverse(o=>{if(!o.isMesh)return;const mn=o.material.name,i=SH.indexOf(mn);o.receiveShadow=true;o.castShadow=!NOSH.test(mn);if(/_flame|caged_sconce/.test(mn)){o.visible=false;return}if(mn==='desk_lamp_arm_01_light')L.lamp=new T.Box3().setFromObject(o).getCenter(new T.Vector3());
  if(i>=0){if(!seen.has(mn)){const m=new T.MeshStandardMaterial({map:st[i*3],normalMap:st[i*3+1],roughnessMap:st[i*3+2],roughness:[.62,.7,1,1,1,.9][i],metalness:0});if(mn==='ceil')m.color.setRGB(.62,.78,.84);m.normalScale.setScalar([.8,1,1.3,1,1.4,1][i]);seen.set(mn,patch(m,'map',{uLA:{value:la},uLB:{value:lb}}))}o.material=seen.get(mn);return}
  const g=o.geometry;if(g.attributes.color){g.setAttribute('aLight',g.attributes.color);g.deleteAttribute('color')}
  if(!seen.has(mn)){const m=new T.MeshStandardMaterial();T.MeshStandardMaterial.prototype.copy.call(m,o.material);m.defines={STANDARD:''};m.vertexColors=false;if(/glass/.test(mn)){m.transparent=true;m.opacity=.28;m.depthWrite=false;m.roughness=.15;m.forceSinglePass=true}if(['curtain','blanket','linen','paper'].includes(mn))m.side=T.DoubleSide;if(m.metalness>.6)m.metalness=.6;if(mn==='paper')m.map=chartTex();seen.set(mn,patch(m,'vtx'))}
  o.material=seen.get(mn);if(mn==='paper'){g.computeBoundingBox();const b=g.boundingBox,q=g.attributes.position,u=new Float32Array(q.count*2);for(let i=0;i<q.count;i++){u[i*2]=(q.getX(i)-b.min.x)/(b.max.x-b.min.x);u[i*2+1]=(q.getY(i)-b.min.y)/(b.max.y-b.min.y);if(g.attributes.normal.getZ(i)<.5)u[i*2]=.03,u[i*2+1]=.97}g.setAttribute('uv',new T.BufferAttribute(u,2))}});
 // things that move: pivot groups at the hinge positions exported from Blender
 L.mv={};for(const[k,[x,y,z,r]]of Object.entries(L.movers)){const n=root.getObjectByName(k);if(!n){console.warn('missing',k);continue}const g=new T.Group();g.position.set(x,y,z);scene.add(g);g.updateMatrixWorld();g.attach(n);L.mv[k]={g,o:g.position.clone(),dir:new T.Vector3(Math.sin(r),0,Math.cos(r)),t:0,v:0};n.traverse(q=>{q.updateMatrix();q.matrixAutoUpdate=false;if(/^Chart/.test(k)||q.material?.name==='steel')q.castShadow=false})}
 root.traverse(o=>{o.matrixAutoUpdate=false});
 lights();nurse(nur,nd,nn);
 // reflections: one cube of the lit ward, prefiltered
 resize();const vis=N.o.visible;N.o.visible=false;const ct=new T.WebGLCubeRenderTarget(128,{type:T.HalfFloatType}),cc=new T.CubeCamera(.1,40,ct);cc.position.set(6.5,1.5,-3.8);const tm=ren.toneMapping;ren.toneMapping=T.NoToneMapping;cc.update(ren,scene);ren.toneMapping=tm;const pm=new T.PMREMGenerator(ren);scene.environment=pm.fromCubemap(ct.texture).texture;scene.environmentIntensity=1.6;pm.dispose();ct.dispose();N.o.visible=vis;
 grid()}

const X={};
function lights(){
 X.torch=new T.SpotLight(0xffe2b8,19,17,.50,.85,1.1);X.torch.castShadow=true;X.torch.shadow.camera.near=.15;X.torch.shadow.camera.far=17;X.torch.shadow.bias=-.0006;X.torch.shadow.normalBias=.02;scene.add(X.torch,X.torch.target);
 X.spill=new T.PointLight(0xffe2b8,.32,4.5,1.6);scene.add(X.spill);
 X.lamp=[0,1].map(()=>{const l=new T.PointLight(0xff9a48,0,5.5,1.7);scene.add(l);return l});
 X.ei=0;
 // bulbs and tubes
 const tube=new T.BoxGeometry(.05,.025,.84),tw=m=>{const q=new T.Mesh(tube,m.material);m.position.x-=.09;q.position.x=.18;m.add(q)};X.t0=emis(tube,0xd8ffe8,2.2,1.5,H-.09,1.6);X.t1=emis(tube,0xd8ffe8,2.2,8.5,H-.09,1.6);tw(X.t0);tw(X.t1);X.g0=glow(1.5,H-.2,1.6,1.9,0xbfffe0,.35);X.g1=glow(8.5,H-.2,1.6,1.9,0xbfffe0,.35);
 const s=new T.SphereGeometry(.035,10,8);{const w=new T.Group(),k=new T.MeshStandardMaterial({color:0x14110e,roughness:.6,envMapIntensity:.3}),ad=(ge,x,y,z,r=0)=>{const m=new T.Mesh(ge,k);m.position.set(x,y,z);m.rotation.x=r;w.add(m)};ad(new T.CylinderGeometry(.075,.085,.03,16),0,0,-.015,1.57);ad(new T.CylinderGeometry(.045,.05,.05,14),0,0,-.05,1.57);for(const z of[-.10,-.16])ad(new T.TorusGeometry(.062,.004,5,20),0,0,z);for(const r of[0,1.57]){const m=new T.Mesh(new T.TorusGeometry(.066,.004,5,14,Math.PI),k);m.rotation.set(-1.57,0,r,'ZYX');m.scale.y=2.1;m.position.z=-.075;w.add(m)}w.position.set(4.9,2.3,0);scene.add(w);const m=emis(s,0xffb060,1.7,4.9,2.3,-.12);m.scale.set(1.35,1.35,2.1);glow(4.9,2.3,-.2,1.2,0xff9040,.42)}{const q=L.lamp||new T.Vector3(17.25,1.2,-3.15);emis(s,0xffc070,3,q.x,q.y,q.z).scale.setScalar(.8);glow(q.x-.05,q.y-.1,q.z,.7,0xff9a48,.4)}X.sb=emis(s,0xffb060,3,4.9,2.6,5.1);X.sg=glow(4.9,2.6,5.1,1.2,0xff9040,.45);
 glow(18.8,2.68,1.6,1.3,0x30ff80,.28);{const c=document.createElement('canvas');c.width=256;c.height=100;const g=c.getContext('2d');g.fillStyle='#04200e';g.fillRect(0,0,256,100);g.strokeStyle='#2fe07a';g.lineWidth=5;g.strokeRect(7,7,242,86);g.fillStyle='#7dffb0';g.font='700 68px Arial,Helvetica,sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('EXIT',128,54);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;const m=new T.Mesh(new T.PlaneGeometry(.49,.19),new T.MeshBasicMaterial({map:t,color:new T.Color(1.5,1.5,1.5)}));m.rotation.y=-Math.PI/2;m.position.set(18.82,2.68,1.6);scene.add(m)}
 L.beds.forEach(b=>{b.gl=glow(b.ns[0]+.08*b.d,.83,b.ns[1]-.06*b.d,.8,0xff8a35,0);b.fl=emis(new T.SphereGeometry(.016,8,6),0xffb060,3,b.ns[0]+.08*b.d,.80,b.ns[1]-.06*b.d);b.fl.scale.y=2;b.fl.visible=false});
 // night sky behind the windows
 const c=document.createElement('canvas');c.width=512;c.height=256;const g=c.getContext('2d');let gr=g.createLinearGradient(0,0,0,256);gr.addColorStop(0,'#2c4470');gr.addColorStop(1,'#0c1424');g.fillStyle=gr;g.fillRect(0,0,512,256);g.strokeStyle='#04070c';g.lineCap='round';
 const br=(x,y,a,l,w)=>{if(w<.6)return;const X_=x+Math.cos(a)*l,Y=y+Math.sin(a)*l;g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(X_,Y);g.stroke();for(let i=0;i<3;i++)br(X_,Y,a+rnd(-.7,.7),l*rnd(.62,.85),w*.62)};for(const x of[60,190,330,460])br(x,262,-1.57+rnd(-.15,.15),52,9);
 const sk=new T.CanvasTexture(c);sk.colorSpace=T.SRGBColorSpace;const sm=new T.MeshBasicMaterial({map:sk,fog:false});let p=new T.Mesh(new T.PlaneGeometry(13,4),sm);p.position.set(6.5,2,-8.9);scene.add(p);p=new T.Mesh(new T.PlaneGeometry(3,3),sm);p.rotation.y=Math.PI/2;p.position.set(-1.9,2,1.6);scene.add(p);
 // moonbeams
 const bm=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,uniforms:{t:{value:0},k:{value:1}},vertexShader:'varying vec2 u;varying vec3 w;void main(){u=uv;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',fragmentShader:'varying vec2 u;varying vec3 w;uniform float t,k;void main(){float d=.7+.3*sin(w.x*3.+w.y*2.+t*.3)*sin(w.z*2.6-t*.22);float a=pow(1.-u.y,1.35)*smoothstep(0.,.12,u.y+.04)*.042*d*smoothstep(.2,1.4,distance(w,cameraPosition));gl_FragColor=vec4(vec3(.42,.62,1.)*a*k,1.);}'});X.beam=bm;
 for(const x of[3.4,6.6,9.8]){const v=[],uv=[],ix=[],dx=-.36*2.9,dy=-.82*2.9,dz=2.9;for(const ox of[-.55,-.2,.2,.55]){const k=v.length/3;for(const[y,q]of[[1.2,0],[2.9,0],[2.9,1],[1.2,1]]){v.push(x+ox+dx*q*1.02,Math.max(.01,y+dy*q),-8+dz*q);uv.push(0,q)}ix.push(k,k+1,k+2,k,k+2,k+3)}
  for(const y of[1.25,1.7,2.3,2.85]){const k=v.length/3;for(const[ox,q]of[[-.55,0],[.55,0],[.55,1],[-.55,1]]){v.push(x+ox+dx*q,Math.max(.01,y+dy*q),-8+dz*q);uv.push(0,q)}ix.push(k,k+1,k+2,k,k+2,k+3)}
  const ge=new T.BufferGeometry();ge.setAttribute('position',new T.Float32BufferAttribute(v,3));ge.setAttribute('uv',new T.Float32BufferAttribute(uv,2));ge.setIndex(ix);scene.add(new T.Mesh(ge,bm))}
 // dust that only shows inside the torch beam or the moonlight
 const n=TOUCH?160:320,dp=new Float32Array(n*3);for(let i=0;i<n*3;i++)dp[i]=Math.random()*6;const dg=new T.BufferGeometry();dg.setAttribute('position',new T.BufferAttribute(dp,3));
 X.dust=new T.Points(dg,new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{t:{value:0},o:{value:new T.Vector3()},tp:{value:new T.Vector3()},td:{value:new T.Vector3()},on:{value:1},px:{value:1},k:{value:1}},vertexShader:`uniform float t,on,px;uniform vec3 o,tp,td;varying float a;void main(){vec3 p=position+vec3(sin(t*.11+position.y*4.)*.4,-t*.035,cos(t*.09+position.x*3.)*.4);p=o+mod(p-o,6.)-3.;vec3 d=p-tp;float r=length(d);float c=smoothstep(.87,.97,dot(d/r,td))*on*2.2/(1.+r*r*.6);a=c*smoothstep(.6,1.3,r);vec4 v=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=px*clamp((.5+fract(position.x*7.))*1.5/max(.4,-v.z),.55,1.3);}`,fragmentShader:'varying float a;uniform float k;void main(){float r=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.86,.66)*a*k*smoothstep(.5,.1,r),1.);}'}));X.dust.frustumCulled=false;scene.add(X.dust);
 // music box and hand torch
 const mb=X.mb=new T.Group(),wood=new T.MeshStandardMaterial({color:0x4a2413,roughness:.45}),br_=new T.MeshStandardMaterial({color:0xc79a45,roughness:.3,metalness:.7});let q=new T.Mesh(new T.BoxGeometry(.2,.09,.14),wood);q.position.y=.045;mb.add(q);q=new T.Mesh(new T.BoxGeometry(.2,.012,.14),wood);q.position.set(0,.15,-.07);q.rotation.x=-1.25;mb.add(q);X.cyl=new T.Mesh(new T.CylinderGeometry(.022,.022,.13,14),br_);X.cyl.rotation.z=1.57;X.cyl.position.y=.095;mb.add(X.cyl);X.mbl=new T.PointLight(0xffb45a,0,3,1.8);X.mbl.position.y=.35;mb.add(X.mbl);mb.visible=false;mb.traverse(o=>o.castShadow=true);scene.add(mb);
 const h=X.hand=new T.Group(),mc=document.createElement('canvas');mc.width=mc.height=64;const mx=mc.getContext('2d'),mg=mx.createRadialGradient(24,20,1,32,32,34);mg.addColorStop(0,'#2c3032');mg.addColorStop(.25,'#121416');mg.addColorStop(.8,'#07090a');mg.addColorStop(1,'#1a1712');mx.fillStyle=mg;mx.fillRect(0,0,64,64);const mt_=new T.CanvasTexture(mc);mt_.colorSpace=T.SRGBColorSpace;/* unlit, so its own beam cannot burn it out */const bl=new T.MeshMatcapMaterial({matcap:mt_});q=new T.Mesh(new T.CylinderGeometry(.021,.021,.19,14),bl);q.rotation.x=1.57;h.add(q);q=new T.Mesh(new T.CylinderGeometry(.036,.023,.06,16),bl);q.rotation.x=-1.57;q.position.z=-.12;h.add(q);q=new T.Mesh(new T.CircleGeometry(.031,16),new T.MeshBasicMaterial({color:0xfff2d8}));q.rotation.y=Math.PI;q.position.z=-.151;h.add(q);cam.add(h)}

function nurse(gltf,nd,nn){const o=N.o=new T.Group();o.add(gltf.scene);scene.add(o);N.u={uPA:{value:new T.Vector3()},uPB:{value:new T.Vector3()}};
 gltf.scene.traverse(m=>{if(!m.isMesh)return;m.castShadow=m.receiveShadow=true;m.frustumCulled=false;const s=m.material.clone();if(s.name==='nurse'){s.map=nd;s.normalMap=nn;s.normalScale=new T.Vector2(1,1);s.color.set(0xc4c0b8);s.roughness=.8;if(/hair/i.test(m.name))s.alphaTest=.38}s.metalness=0;s.side=T.DoubleSide;m.material=patch(s,'probe',N.u)});
 N.mix=new T.AnimationMixer(gltf.scene);N.cl={};N.lid=[];const by=n=>gltf.animations.find(a=>a.name===n),op=by('open'),sh=by('shut');
 for(const t of op.tracks){if(!t.name.endsWith('.quaternion'))continue;const u=sh.tracks.find(q=>q.name===t.name);if(!u)continue;const a=new T.Quaternion().fromArray(t.values),b=new T.Quaternion().fromArray(u.values);if(a.angleTo(b)>.03)N.lid.push({n:t.name,b:gltf.scene.getObjectByName(t.name.slice(0,-11)),a,s:b})}
 const lids=new Set(N.lid.map(l=>l.n));for(const c of gltf.animations){if(c===op||c===sh)continue;c.tracks=c.tracks.filter(t=>!lids.has(t.name));const a=N.mix.clipAction(c);if(['leanIn','tuck','grab'].includes(c.name)){a.setLoop(T.LoopOnce);a.clampWhenFinished=true}N.cl[c.name]=a}
 gltf.scene.traverse(b=>{if(b.isBone){if(b.name==='head')N.head=b;if(b.name==='eyeL')N.eL=b;if(b.name==='eyeR')N.eR=b}});N.of=new T.Vector3();N.fk=0;
 // which way is forward for the head bone: read once from the rest pose, where she looks straight ahead
 o.updateMatrixWorld(true);N.hq=N.head.getWorldQuaternion(new T.Quaternion());N.eq=N.eL.getWorldQuaternion(new T.Quaternion());N.er=[N.eL,N.eR].map(b=>[b,b.quaternion.clone()]);anim('idle',0)}
function anim(k,f=.35,sp=1){const a=N.cl[k];a.timeScale=sp;if(N.an===k)return;a.reset().setEffectiveWeight(1).play();a.timeScale=sp;if(N.an)N.cl[N.an].crossFadeTo(a,f,false);N.an=k}

function resize(){const w=innerWidth,h=innerHeight,dpr=Math.min(devicePixelRatio||1,[1,1.5,2][quality])*(TOUCH&&quality<2?.9:1);ren.setPixelRatio(dpr);ren.setSize(w,h,false);cam.aspect=w/h;cam.fov=cam.aspect>1.9?62:70;cam.updateProjectionMatrix();X.hx=Math.min(.3,.3*Math.tan(cam.fov*.00873)*cam.aspect);X.hand.scale.setScalar(.55);X.dust.material.uniforms.px.value=dpr*2;/* with bloom these are tone-mapped later, without it they go straight to the screen */X.beam.uniforms.k.value=quality===2?.32:2.0;X.dust.material.uniforms.k.value=quality===2?.1:.34;
 if(quality===2&&!comp){const rt=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,samples:4});comp=new T.EffectComposer(ren,rt);comp.addPass(new T.RenderPass(scene,cam));bloom=new T.UnrealBloomPass(new T.Vector2(w/2,h/2),.42,.7,.55);comp.addPass(bloom);comp.addPass(new T.OutputPass())}
 if(comp){comp.setPixelRatio(dpr);comp.setSize(w,h)}
 const s=X.torch,k=[512,1024,2048][quality];s.castShadow=quality>0;if(s.shadow.mapSize.x!==k){s.shadow.mapSize.set(k,k);if(s.shadow.map){s.shadow.map.dispose();s.shadow.map=null}}}
function setQ(q){quality=clamp(q,0,2);resize()}

/* ================================================================== walls and paths */
const CS=.2,GX=-1.2,GZ=-8.2,GW=103,GH=78;let base;
const doorBox={office:[15.6,-.05,16.6,.25],store:[4.4,2.95,5.4,3.25],exit:[19,.9,19.3,2.3]};
function grid(){base=new Uint8Array(GW*GH);const R=.27;for(let j=0;j<GH;j++)for(let i=0;i<GW;i++){const x=GX+i*CS,z=GZ+j*CS;let ok=Object.values(L.rooms).some(r=>x>r[0]-.01&&x<r[2]+.01&&z>r[1]-.3&&z<r[3]+.3);
  if(ok)for(const w of L.walls)if(x>w[0]-R&&x<w[2]+R&&z>w[1]-R&&z<w[3]+R){ok=false;break}if(ok)for(const w of L.cols)if(x>w[0]-R&&x<w[2]+R&&z>w[1]-R&&z<w[3]+R){ok=false;break}base[j*GW+i]=ok?0:1}}
const inB=(x,z,b,r=0)=>x>b[0]-r&&x<b[2]+r&&z>b[1]-r&&z<b[3]+r;
const shut=k=>!G.open[k];
const blocked=(i,j)=>{if(i<0||j<0||i>=GW||j>=GH||base[j*GW+i])return true;const x=GX+i*CS,z=GZ+j*CS;for(const k in doorBox)if(shut(k)&&inB(x,z,doorBox[k],.1))return true;return false};
function path(ax,az,bx,bz){const near=(x,z)=>{const i=Math.round((x-GX)/CS),j=Math.round((z-GZ)/CS);for(let r=0;r<9;r++){let best=null,bd=1e9;for(let a=-r;a<=r;a++)for(let b=-r;b<=r;b++)if(Math.max(Math.abs(a),Math.abs(b))===r&&!blocked(i+a,j+b)){const d=a*a+b*b;if(d<bd){bd=d;best=[i+a,j+b]}}if(best)return best}return[i,j]};
 const s=near(ax,az),e=near(bx,bz),S=s[1]*GW+s[0],E=e[1]*GW+e[0],g=new Float32Array(GW*GH).fill(1e9),fr=new Int32Array(GW*GH).fill(-1),done=new Uint8Array(GW*GH),hp=[];const h=n=>Math.hypot(n%GW-e[0],(n/GW|0)-e[1]);
 const push=(n,f)=>{let i=hp.push([f,n])-1;while(i){const p=i-1>>1;if(hp[p][0]<=f)break;hp[i]=hp[p];i=p}hp[i]=[f,n]},pop=()=>{const r=hp[0],l=hp.pop();if(hp.length){let i=0;for(;;){let c=2*i+1;if(c>=hp.length)break;if(c+1<hp.length&&hp[c+1][0]<hp[c][0])c++;if(hp[c][0]>=l[0])break;hp[i]=hp[c];i=c}hp[i]=l}return r};
 g[S]=0;push(S,h(S));while(hp.length){const n=pop()[1];if(n===E)break;if(done[n])continue;done[n]=1;const x=n%GW,y=n/GW|0;for(let a=-1;a<2;a++)for(let b=-1;b<2;b++){if(!a&&!b||blocked(x+a,y+b)||a&&b&&(blocked(x+a,y)||blocked(x,y+b)))continue;const m=n+a+b*GW,c=g[n]+Math.hypot(a,b);if(c<g[m]){g[m]=c;fr[m]=n;push(m,c+h(m))}}}
 if(fr[E]<0&&S!==E)return null;const o=[];for(let n=E;n>=0;n=fr[n])o.push({x:GX+n%GW*CS,z:GZ+(n/GW|0)*CS});o.reverse();
 const r=[o[0]];let i=0;while(i<o.length-1){let j=Math.min(o.length-1,i+18);while(j>i+1&&!clear(o[i],o[j]))j--;r.push(o[j]);i=j}return r}
function clear(a,b){const n=Math.ceil(Math.hypot(b.x-a.x,b.z-a.z)/.1);for(let i=1;i<n;i++){const k=i/n;if(blocked(Math.round((mix(a.x,b.x,k)-GX)/CS),Math.round((mix(a.z,b.z,k)-GZ)/CS)))return false}return true}
function seg(ax,az,bx,bz,b){let t0=0,t1=1;for(const[p,d,lo,hi]of[[ax,bx-ax,b[0],b[2]],[az,bz-az,b[1],b[3]]]){if(Math.abs(d)<1e-6){if(p<lo||p>hi)return false;continue}let u=(lo-p)/d,v=(hi-p)/d;if(u>v)[u,v]=[v,u];t0=Math.max(t0,u);t1=Math.min(t1,v);if(t0>t1)return false}return true}
function los(){for(const w of L.walls)if(seg(N.x,N.z,P.x,P.z,w))return false;for(const k in doorBox)if(shut(k)&&seg(N.x,N.z,P.x,P.z,doorBox[k]))return false;const h=P.crouch?.75:1.45;for(const c of L.cols)if(c[4]>h&&seg(N.x,N.z,P.x,P.z,c)&&!inB(P.x,P.z,c,.05))return false;return true}
function collide(o,r){for(let k=0;k<2;k++)for(const s of[L.walls,L.cols,Object.keys(doorBox).filter(shut).map(k=>doorBox[k])])for(const b of s){const cx=clamp(o.x,b[0],b[2]),cz=clamp(o.z,b[1],b[3]),dx=o.x-cx,dz=o.z-cz,d=Math.hypot(dx,dz);if(d>=r)continue;if(d>1e-5){o.x=cx+dx/d*r;o.z=cz+dz/d*r}else{const m=[o.x-b[0],b[2]-o.x,o.z-b[1],b[3]-o.z],i=m.indexOf(Math.min(...m));if(i===0)o.x=b[0]-r;else if(i===1)o.x=b[2]+r;else if(i===2)o.z=b[1]-r;else o.z=b[3]+r}}}
const walled=o=>L.walls.some(w=>seg(P.x,P.z,o.x,o.z,w))||!o.dr&&Object.keys(doorBox).some(k=>shut(k)&&seg(P.x,P.z,o.x,o.z,doorBox[k]));
const roomOf=(x,z)=>{for(const k in L.rooms){const r=L.rooms[k];if(inB(x,z,r,.1))return k}return'corridor'};

/* ================================================================== the night */
const PAT={1:['Mr. H. Pell','Came in for his heart. Talks to the ceiling.'],2:['Mrs. A. Dunmore','Cries if she is moved.'],3:['Miss R. Coyle','Hears someone walking. Nobody is walking.'],4:['Mr. T. Asher','Time of death 3:10 AM.'],5:['Mrs. E. Varley','Asks every night when she can go home.'],6:['Miss I. Marsh','Nine years old. Counts the bells.']};
const POS=['back','left','right'],POST={back:'Flat on the back',left:'On the left side',right:'On the right side'};
function reset(){
 Object.assign(G,{slips:0,pp:0,t:0,bell:52,phase:'free',round:0,open:{office:false,store:false},got:[0,0,0],box:0,boxT:0,caught:0,hint:0,peak:0,perfect:0,hour:0,over:false,exitT:0,bt:0,paper:false,beds:0,missed:0,bedHint:0,lh:0,hs:0,fade:0});
 Object.assign(P,{x:6.6,z:1.5,yaw:0,pitch:0,crouch:false,run:false,torch:true,bed:null,post:'back',air:1,hold:false,holdT:0,eye:1.6,step:0,bob:0,lx:0,ly:0,mx:0,mz:0,gasp:0,ht:null,hk:0,moved:0,spd:0,ul:false,vx:0,vz:0,tr:false,te:false,th:false});
 Object.assign(N,{x:17.6,z:1.6,yaw:-Math.PI/2,st:'patrol',wake:12,path:null,t:0,eyeC:1,step:0,see:0,lost:0,list:[],bed:null,tgt:null,chk:0,v:0,tag:'asleep',wait:0,k:0,miss:0,did:false,pend:false,hop:0,heard:1,last:null,bad:[]});
 L.beds.forEach(b=>{b.used=b.id===4;b.dead=b.id===4;b.want=pick(POS);b.wl=Math.random()<.5;b.lamp=Math.random()<.5;b.read=b.seen=false});
 // make the first bed people see the simplest one
 for(const k in L.mv){const m=L.mv[k];m.t=m.v=0;m.g.position.copy(m.o);m.g.rotation.y=0}
 for(const k of['office','store'])L.mv[k==='office'?'DoorOffice':'DoorStore'].v=0;
 const w=shuf([1,2,3,4,5,6]);G.spots=[];const add=(id,x,y,z,mv,item,nm)=>G.spots.push({id,x,y,z,mv,item,nm,done:false});
 L.beds.forEach(b=>add('ns'+b.id,b.ns[0],.52,b.ns[1]+.2*b.d,'NS'+b.id+'_drawer',w[0]===b.id?'form':w[1]===b.id?'box':w[2]===b.id?'note':null,'bedside drawer'));
 const o=shuf(['stamp',null,null,null]);add('d1',16.2,.63,-3.7,'Desk_drawer_01',o[0],'desk drawer');add('d3',16.2,.32,-3.7,'Desk_drawer_03',o[1],'lower drawer');add('co',18.25,.97,-1.3,'CabO_drawer',o[2],'cabinet drawer');add('sc',14.0,.4,-1.0,null,o[3],'suitcase');
 const s=shuf(['band',null,null,null]);add('cs',6.85,.97,5.6,'CabS_drawer',s[0],'cabinet drawer');add('r1',2.7,1.0,5.4,null,s[1],'shelves');add('r2',4.6,1.0,6.5,null,s[2],'shelves');add('bx',6.9,.4,3.95,null,s[3],'boxes');
 X.mb.visible=false;X.mbl.intensity=0;B.classList.remove('inbed');$('chart').classList.remove('on');N.o.visible=true;anim('idle',0);hud(true)}
const ITEM={form:['Discharge form','Paper 1 of 3. It still needs a stamp.',0],stamp:['Doctor’s stamp','That makes the form official.',1],band:['Wristband','Nobody leaves without one.',2]};
function noise(x,z,r,amt){const d=Math.hypot(N.x-x,N.z-z);if(d>r||N.st==='caught')return;wake(amt*(1-.55*d/r));if(N.st==='hunt'){N.tgt={x,z};N.path=null;return}if((N.wake>=40||amt>8)&&['patrol','look'].includes(N.st))go('look',{x,z})}
function wake(v){N.wake=clamp(N.wake+v,0,100);G.peak=Math.max(G.peak,N.wake)}
function go(st,t){N.st=st;N.t=0;N.tgt=t||null;N.path=null;N.rp=0}
// one door per finished round, whether or not the round went well
const due=()=>G.perfect>0&&!G.open.office?'office':G.perfect>1&&!G.open.store?'store':null;
const objective=()=>{if(P.bed)return P.bed.used&&G.phase!=='round'?'This bed is done. Get up and use a different one next time.':P.bed.read?'':'You have not read the chart for this bed.';const g=G.got;if(g[0]&&g[1]&&g[2])return'Leave by the green exit at the end of the corridor.';
 if(N.st==='hunt'||N.st==='rise')return'Get well away from her and into an empty bed.';if(G.phase!=='free')return'Get into an empty bed and match its chart.';
 if(!G.beds)return'Read the chart at the foot of a bed.';const m=[];if(!g[0])m.push('the ward drawers');if(!g[1]&&G.open.office)m.push('the office');if(!g[2]&&G.open.store)m.push('the store room');
 return m.length?'Search '+m.join(', ')+'.':due()?'She is about to unlock the '+(due()==='office'?'office.':'store room.'):G.open.office?'She unlocks the store room when she next tucks you in.':'She unlocks the office once she has tucked you in.'};

function interact(){// everything usable from where the player stands
 const o=[];const g=G.got;
 if(P.bed)return[{x:P.x,y:1,z:P.z,l:'Get up',hold:.25,a:leaveBed,any:1}];
 for(const s of G.spots)if(!s.done)o.push({...s,l:'Search the '+s.nm,hold:1.1,s,a:()=>search(s)});
 // once a chart has been read the bed behind it is easier to pick, and much easier when she is coming
 const rush=G.phase!=='free'||N.st==='hunt'||N.st==='rise';for(const b of L.beds){o.push({x:b.foot[0],y:.95,z:b.foot[1]-.45*b.d,l:'Read chart, bed '+b.id,hold:0,a:()=>chart(b),r:1.7,w:N.st==='hunt'||N.st==='rise'||b.read&&rush&&!b.used?1:b.read?.25:0});if(!b.used)o.push({x:b.x,y:.65,z:b.z,l:'Get into bed '+b.id,hold:.5,a:()=>enterBed(b),r:1.75,w:b.read||rush?0:.25})}
 o.push({x:18.95,y:1.1,z:1.6,l:g[0]&&g[1]&&g[2]?'Unbolt the exit':'Exit: you need the form, stamp and wristband',hold:g[0]&&g[1]&&g[2]?3:0,a:exit,r:1.9,dr:1});
 if(shut('office'))o.push({x:16.1,y:1.1,z:.1,l:'Office, locked',hold:0,dr:1,a:()=>rattle('She unlocks it once she has tucked you in.')});if(shut('store'))o.push({x:4.9,y:1.1,z:3.1,l:'Store room, locked',hold:0,dr:1,a:()=>rattle('She unlocks it after tucking you in a second time.')});
 if(X.mb.visible&&G.boxT<=0)o.push({x:X.mb.position.x,y:.15,z:X.mb.position.z,l:'Pick up the music box',hold:.3,a:()=>{X.mb.visible=false;G.box=1;hud(true)},r:1.8});
 return o.filter(q=>Math.hypot(q.x-P.x,q.z-P.z)<2&&!walled(q))}
const fv=new T.Vector3(),tv=new T.Vector3();
function target(){let best=null,bs=0;cam.getWorldDirection(fv);for(const o of interact()){if(o.any)return o;tv.set(o.x-cam.position.x,o.y-cam.position.y,o.z-cam.position.z);const d=tv.length(),fd=Math.hypot(tv.x,tv.z);if(fd>(o.r||1.6))continue;const a=tv.dot(fv)/d;if(a<.72)continue;const s=a*a*2-fd*.28-(o.w||0);if(s>bs||!best){bs=s;best=o}}return best}
function rattle(t){thud(140,.25);msg('Locked',t,3);noise(P.x,P.z,6,6)}
function search(s){s.done=true;if(s.mv){L.mv[s.mv].v=1;play('drawer_open',.8,rnd(.94,1.06))}else hiss(0,.35,900,.12);noise(P.x,P.z,P.crouch?3.5:6.5,P.crouch?3:7);
 if(ITEM[s.item]){const[a,b,i]=ITEM[s.item];G.got[i]=1;msg(a,b);tone(660,0,.5,.1);tone(990,.09,.7,.08)}
 else if(s.item==='box'){G.box=1;msg('Music box',TOUCH?'Tap Music box to wind it up and leave it. She walks to it and calms down.':'Press M to wind it up and leave it. She walks to it and calms down.',7);tone(1318,0,.8,.1);tone(1568,.15,.9,.1)}
 else if(s.item==='note')paper('<small>Folded under the lining</small><h3>If you are reading this</h3><p style="color:#26221a;font-size:15px">She cannot see you while she sleeps. She only hears. If her eyes open, do not run in the corridor. Get well ahead of her and climb into any bed. She only drags you out if she is close behind and sees you do it.</p>');
 else msg('Nothing useful','',1.6);hud(true)}
function paper(h){$('chart').firstElementChild.innerHTML=h+'<button id="cx">Put it back</button>';$('chart').classList.add('on');G.paper=true;$('cx').onclick=shutPaper;hiss(0,.2,2600,.07)}
function shutPaper(){if(!G.paper)return;G.paper=false;$('chart').classList.remove('on')}
function chart(b){b.read=true;G.beds=1;const[n,t]=PAT[b.id];paper(`<small>St. Brigid’s, Ward 13. Bed ${b.id}</small><h3>${n}</h3>`+(b.dead?'<div class="no">Deceased</div><p style="color:#26221a;font-size:15px">'+t+' Do not use this bed.</p>':b.used?'<div class="no">Discharged</div><p style="color:#26221a;font-size:15px">She has already seen to this one. Find another bed.</p>':`<dl><dt>Sleeps</dt><dd>${POST[b.want]}</dd><dt>Lamp</dt><dd>${b.wl?'Leave it on':'Keep it off'}</dd><dt>Notes</dt><dd>${t}</dd></dl>`))}
function enterBed(b){P.bed=b;P.post=b.want==='back'?pick(['left','right']):'back';P.lx=P.ly=0;P.hold=false;P.crouch=false;P.x=b.x+.02;P.z=b.z-.6*b.d;b.seen=N.st==='hunt'&&N.lost<.7&&Math.hypot(N.x-P.x,N.z-P.z)<3.2;hiss(0,.5,700,.16);thud(55,.2);noise(P.x,P.z,3,2);B.classList.add('inbed');if(!G.bedHint){G.bedHint=1;msg('Bed '+b.id,'Turn over and set the lamp the way the chart says, then wait. Hold your breath only when she leans in.',8)}hud(true)}
function leaveBed(){const b=P.bed;P.bed=null;P.x=b.x+.8*b.d;P.z=b.z+.25*b.d;P.yaw=b.d>0?Math.PI:0;P.pitch=0;P.hold=false;hiss(0,.4,800,.14);B.classList.remove('inbed');if(N.st==='check'&&N.bed===b){wake(60);say('spot0',1)}hud(true)}
function turn(d){if(!P.bed)return;const i=clamp(['right','back','left'].indexOf(P.post)+d,0,2),n=['right','back','left'][i];if(n===P.post)return;P.post=n;P.moved=time;hiss(0,.3,600,.1);if(N.st==='check'&&N.bed===P.bed&&N.chk>=1){wake(22);msg('She felt you move','',2)}hud(true)}
function lamp(){const b=P.bed;if(!b)return;b.lamp=!b.lamp;tone(1800,0,.04,.12,'square');if(N.st==='check'&&N.bed===b&&N.chk>=1){wake(22);msg('She saw the lamp change','',2)}hud(true)}
function musicBox(){if(P.bed||!G.box)return;G.box=0;const o={x:P.x,z:P.z};for(let i=0;i<7;i++){o.x-=Math.sin(P.yaw)*.1;o.z-=Math.cos(P.yaw)*.1;collide(o,.16)}X.mb.position.set(o.x,0,o.z);X.mb.rotation.y=P.yaw;X.mb.visible=true;G.boxT=15;lullaby(o);N.heard=0;for(const b of L.beds)b.seen=false;msg('Wound up','She is coming to listen. Get clear.',3);hud(true)}
function exit(){if(!(G.got[0]&&G.got[1]&&G.got[2])){thud(110,.3);return}G.over=true;mode='end';L.mv.DoorExit.v=1;thud(48,.8);end(true)}
function end(win){mode='end';document.exitPointerLock&&document.exitPointerLock();$('eh').textContent=win?'Discharged':'You never left';const m=Math.floor(G.t/60),s=String(Math.floor(G.t%60)).padStart(2,'0');
 $('ep').textContent=win?`You walked out in ${m}:${s}. ${G.perfect} of ${G.round} bed checks were perfect, and she got to ${Math.round(G.peak)}% awake. ${G.peak<40?'She never stirred. She still thinks you are asleep in there.':G.peak<75?'She stirred, but she will not remember you.':'She remembers your face.'}`:'She caught you twice. By morning your name is on a chart at the foot of a bed.';
 setTimeout(()=>{$('end').classList.add('on');B.classList.remove('play')},win?900:200)}

/* ================================================================== Sister Agnes */
const ROUTE=[[15,1.6],[10,1.6],[6.6,1.6],[2,1.6],[6.6,-3.9],[3.4,-4],[9.6,-4],[12,-4],[6.6,-2.4],[17.8,1.6]];
const bedSide=b=>({x:b.x+.78*b.d,z:b.z-.66*b.d});
function follow(dt,sp,an,k){if(!N.path||N.rp<=0&&N.live){N.path=path(N.x,N.z,N.tgt.x,N.tgt.z);N.pi=1;N.rp=.4;if(!N.path){N.path=null;return true}}N.rp-=dt;
 const w=N.path[N.pi];if(!w){N.path=null;return true}const dx=w.x-N.x,dz=w.z-N.z,d=Math.hypot(dx,dz),last=N.pi>=N.path.length-1;if(d<(last?.12:.22)){N.pi++;if(last){N.path=null;return true}return false}
 const want=Math.atan2(dx,dz),da=angd(N.yaw,want);N.yaw+=clamp(da,-dt*(sp>1.5?7:3.4),dt*(sp>1.5?7:3.4));N.v=damp(N.v,sp*clamp(1.25-Math.abs(da)*.8,.12,1),6,dt);const mv=Math.min(d,N.v*dt);N.x+=dx/d*mv;N.z+=dz/d*mv;anim(an,.4,Math.max(.35,N.v*k));
 N.step+=mv;const st=sp>1.5?.68:.37;if(N.step>st){N.step=0;play('step'+(1+Math.random()*6|0),sp>1.5?1.3:.62,sp>1.5?.86:.7,N)}return false}
function agnes(dt){N.t+=dt;const pd=Math.hypot(P.x-N.x,P.z-N.z),old=N.tag;N.live=false;
 // what she can make out
 let sees=false;const aw=N.wake>=75||N.st==='hunt',st=N.wake>=40;if((st||aw)&&!P.bed&&N.st!=='caught'&&N.st!=='box'){const r=aw?10:P.torch?5.5:3.6,a=Math.abs(angd(N.yaw,Math.atan2(P.x-N.x,P.z-N.z)));if(pd<r&&a<(aw?1.15:.75)&&los())sees=true}
 N.see=clamp(N.see+(sees?dt*(aw?3:.55)*(1.6-pd/10):-dt*.7),0,1);if(sees)N.last={x:P.x,z:P.z};
 if(st&&!aw&&N.see>=1){wake(100);}
 if(!P.bed&&pd<.62&&N.st!=='caught'&&N.st!=='hunt'&&time>(N.bump||0)){N.bump=time+2.5;wake(26);say('patrol1');if(N.st!=='check')go('look',{x:P.x,z:P.z})}
 N.tag=N.wake>=75?'awake':N.wake>=40?'stirring':'asleep';
 if(N.tag==='awake'&&!['hunt','caught','rise','box'].includes(N.st)&&!(N.st==='check'&&N.chk>2)){if(G.phase==='round')roundOver(false);go('rise');N.lost=0;N.last=null;msg('She is awake',P.bed?'Stay in bed and she will lose interest.':'Get well away from her and into an empty bed.',4.5);say(P.bed?'spot5':'spot0',1);play('laugh3',.8,1,N)}
 if(old!==N.tag&&N.tag==='stirring'&&old==='asleep'){tone(98,0,1.6,.18,'sawtooth');if(!G.hs){G.hs=1;msg('She is stirring','Her eyes are half open. Keep quiet and stay out of her way.',4.5)}}
 const calm={hunt:0,rise:0,caught:0,box:9,check:0,round:.35,patrol:.6,look:.5,listen:.4,unlock:.4}[N.st]??.5;N.wake=clamp(N.wake-calm*dt,0,100);
 N.eyeC=damp(N.eyeC,N.st==='caught'||N.tag==='awake'?0:N.tag==='stirring'?.5:1,3,dt);
 switch(N.st){
 case'patrol':if(!N.tgt){N.wait=(N.wait||0)-dt;anim('idle',.6);N.v=0;if(N.wait>0)break;const c=ROUTE.concat(G.open.office?[[15,-2.2],[17.6,-2]]:[],G.open.store?[[4.9,4.4],[5.6,5.6]]:[]).filter(p=>Math.hypot(p[0]-N.x,p[1]-N.z)>2.5),p=pick(c);N.tgt={x:p[0],z:p[1]};N.path=null;if(Math.random()<.35)say(pick(['patrol2','patrol6']))}
  if(follow(dt,.8,'walk',1.9)){N.tgt=null;N.wait=rnd(1.5,4)}break;
 case'look':if(N.t<.9){anim('listen',.3);N.v=0;if(N.tgt)face(N.tgt,dt,2.5);break}if(!N.tgt){anim('listen',.35);if(N.t>4.2){if(N.miss){N.miss=0}go('patrol')}break}if(follow(dt,1.15,'walk',1.9)){N.tgt=null;N.t=1;if(N.wake>40)say(pick(['search0','search1','check0']))}break;
 case'round':{const b=N.list[0];if(!b){if(!N.miss&&!N.did){N.miss=1;wake(G.missed++?70:50);say('lost0',1);P.bed?msg('She has already done this bed','Use a different bed for every check.',4.5):msg('She counted. One bed is empty.','Stay out of sight until she settles.',4.5);go('look',{x:P.x+rnd(-2,2),z:P.z+rnd(-2,2)});roundOver(false)}else roundOver(true);break}
  if(!N.tgt){N.tgt=bedSide(b);N.path=null}if(follow(dt,1.25,'walk',1.9)){N.v=0;N.bed=b;N.t=0;N.chk=0;N.st='check';N.bad=[];N.tgt=null}break}
 case'check':check(dt);break;
 case'unlock':if(!N.k){if(follow(dt,1,'walk',1.9)){N.k=1;N.t=0;N.v=0}break}anim('idle',.3);face({x:N.dx,z:N.dz},dt,4);if(N.k===1&&N.t>.7){N.k=2;for(let i=0;i<5;i++)tone(rnd(2400,4200),i*.11,.08,.09,'triangle',A.np)}if(N.t>1.7){N.k=0;G.open[N.door]=true;L.mv[N.door==='office'?'DoorOffice':'DoorStore'].v=1;tone(75,0,.7,.25,'sawtooth',A.np);msg(N.door==='office'?'The office is open':'The store room is open',N.door==='office'?'Right-hand end of the corridor.':'Across the corridor from the ward.',5);go('patrol',N.door==='office'?{x:2,z:1.6}:{x:12,z:-4});hud(true)}break;
 case'box':if(N.tgt){N.live=false;if(follow(dt,1.35,'walk',1.9)){N.tgt=null;N.v=0}}else{anim('idle',.5);face(X.mb.position,dt,3)}if(Math.hypot(N.x-X.mb.position.x,N.z-X.mb.position.z)<2.2)N.wake=Math.max(0,N.wake-7*dt);if(G.boxT<=0)go('patrol');break;
 case'rise':anim('listen',.25,1.6);N.v=0;face(P,dt,4);if(N.t>1.5)go('hunt',{x:P.x,z:P.z});break;
 case'hunt':{if(sees){N.lost=0;N.tgt={x:P.x,z:P.z};N.live=true}else N.lost+=dt;if(!N.tgt){anim('listen',.3,1.5);N.v=0;if(N.t>rnd(1,2)){N.t=0;N.tgt={x:clamp(N.x+rnd(-5,5),-.5,18.5),z:clamp(N.z+rnd(-4,4),-7.5,2.6)}}}else if(follow(dt,sees?2.95:2.3,'hunt',.62)){N.tgt=null;N.t=0;if(N.last&&N.lost<3){N.tgt=N.last;N.last=null}}
  if(sees&&Math.random()<dt*.28)say(pick(['chase0','chase1','chase3','chase5']));if(!sees&&N.lost>2&&Math.random()<dt*.16)say(pick(['lost0','lost2','search0']));
  const inbed=P.bed&&P.bed.seen;if(pd<.95&&(sees||inbed&&P.bed)||inbed&&pd<1.3){catchP();break}if(inbed)N.tgt=bedSide(P.bed);
  if(N.lost>(P.bed?6:11)&&!inbed){N.wake=52;N.see=0;go('look',null);N.t=1;if(G.phase==='bell')G.bt=Math.max(G.bt,12);else G.bell=Math.max(G.bell,20);say('patrol6');msg('She lost you','She is falling back asleep.',3);if(P.bed)P.bed.seen=false}break}
 case'caught':anim('grab',.12);N.t>2.1&&afterCatch();break}
 // round bookkeeping
 if(G.phase==='bell'&&G.bt<=0&&['patrol','look'].includes(N.st)){G.phase='round';const o=shuf(L.beds.filter(b=>!b.dead&&b!==P.bed)).slice(0,2);N.list=o;N.did=false;N.pend=true;N.hop=0;N.miss=0;go('round');say('patrol2',1)}
 // the music box, a bump or a noise can pull her away; she always comes back to what she was doing
 if(!N.heard&&G.boxT>0&&!['check','caught'].includes(N.st)){N.heard=1;go('box',{x:X.mb.position.x,z:X.mb.position.z})}
 if(N.st==='patrol'&&G.phase==='round')go('round');
 if(N.st==='patrol'&&G.phase==='free'&&due()){const d=N.door=due(),of=d==='office';N.dx=of?16.1:4.9;N.dz=of?-1:4;N.k=0;go('unlock',of?{x:16.1,z:.75}:{x:4.9,z:2.3})}
 if(N.st==='round'&&N.pend&&N.list.length<=1&&!N.tgt||N.st==='round'&&N.pend&&!N.list.length){if(P.bed&&!P.bed.used){N.list=[P.bed];N.pend=false}else if(!N.list.length)N.pend=false}
 N.o.position.set(N.x,0,N.z);N.o.rotation.y=N.yaw}
function face(p,dt,s){N.yaw+=clamp(angd(N.yaw,Math.atan2(p.x-N.x,p.z-N.z)),-dt*s,dt*s)}
function check(dt){const b=N.bed,me=P.bed===b;face({x:b.x,z:N.z},dt,3.5);
 if(!me){anim(N.t<.5?'idle':'listen',.4);if(N.t>2){N.list.shift();if(!N.pend&&!N.hop&&!N.did){N.hop=1;N.pend=true}N.st='round';N.tgt=null}return}
 // 0 arrives, 1 bends down, 2 leans over the pillow, 3 tucks in or straightens up
 if(N.chk===0){anim('idle',.4);if(N.t>1.3){N.chk=1;N.t=0;anim('leanIn',.2);if(!G.lh){G.lh=1;msg('Hold your breath',TOUCH?'Keep Hold breath pressed until she stands up.':'Keep Space held until she stands up.',4)}}}
 else if(N.chk===1){if(N.t>1.35){N.chk=2;N.t=0;N.br=0;anim('lean',.15)}}
 else if(N.chk===2){if(!P.hold&&N.t>.55){N.br+=dt;if(N.br>.45){N.br=-9;N.bad.push('She felt you breathing')}}if(N.t>3.8){b.used=N.did=true;
   if(P.post!==b.want)N.bad.push('You were lying the wrong way');if(b.lamp!==b.wl)N.bad.push(b.wl?'The lamp should be on':'The lamp should be off');N.chk=3;N.t=0;if(!N.bad.length){anim('tuck',.25);G.perfect++;wake(-25);say('patrol6',1);msg('She tucks you in','A good patient. Stay still until she leaves.',3.5)}else{anim('leanIn',.2);N.cl.leanIn.time=1.4;N.cl.leanIn.timeScale=-1;G.slips=(G.slips||0)+1;wake(30*N.bad.length+(N.bad.includes('She felt you breathing')?16:0)+(G.slips-1)*12);say('empty0',1);msg(N.bad[0],[...N.bad.slice(1),'No tucking in, so no new door. Try another bed at the next bell.'].join('. '),6)}}}
 else if(N.t>(N.bad.length?1.5:2.3)){N.cl.leanIn.timeScale=1;b.used=true;N.did=true;N.list=[];if(N.st==='check'){N.st='round';N.tgt=null;N.pend=false}}}
function roundOver(ok){if(G.phase==='free')return;G.phase='free';G.round++;G.bell=!(G.perfect>(G.pp||0))?48:G.round===1?85:78;G.pp=G.perfect;if(ok&&P.bed&&P.bed.used)msg('Bed '+P.bed.id+' is done','Get up. You need a different bed next time.',4.5);
 // never run out of beds: once all five are done they are made up again with new charts
 if(L.beds.every(b=>b.used)){for(const b of L.beds)if(!b.dead&&b!==P.bed){b.used=b.read=false;b.want=pick(POS);b.wl=Math.random()<.5}msg('Every chart has changed','The beds can be used again. Read a chart first.',6)}
 if(ok)go('patrol');hud(true)}
function catchP(){go('caught');G.caught++;const f=P.bed;P.look=1;N.yaw=Math.atan2(P.x-N.x,P.z-N.z);const d=.72;if(!f){N.x=P.x-Math.sin(N.yaw)*d;N.z=P.z-Math.cos(N.yaw)*d}N.o.position.set(N.x,0,N.z);N.o.rotation.y=N.yaw;play('laugh0',1.5,1.05);thud(42,1);tone(1900,0,.7,.09,'sawtooth');tone(2013,0,.7,.09,'sawtooth');say('caught0',1)}
function afterCatch(){if(G.caught>=2){end(false);return}// first time she just puts you back to bed
 const b=pick(L.beds.filter(q=>!q.used&&q!==P.bed));if(P.bed)P.bed=null;G.fade=1;roundOver(false);N.last=null;G.bedHint=1;for(const q of L.beds)q.seen=false;N.wake=18;N.x=6.6;N.z=1.6;go('patrol');N.see=0;P.look=0;G.bell=Math.max(G.bell,40);if(b)enterBed(b);else{P.x=6.6;P.z=-4}say('caught1',1);msg('She put you back to bed','Next time she will not be so gentle.',6);hud(true)}

/* ================================================================== one tick */
const K={};
function tick(dt){time+=dt;G.t+=dt;const b=P.bed;
 if(G.paper){/* reading does not stop the night */}
 // look and move
 let ix=(K.KeyD?1:0)-(K.KeyA?1:0)+P.mx,iz=(K.KeyS?1:0)-(K.KeyW?1:0)+P.mz;const l=Math.hypot(ix,iz);if(l>1){ix/=l;iz/=l}if(b||G.paper||N.st==='caught')ix=iz=0;
 P.run=(K.ShiftLeft||K.ShiftRight||P.tr)&&!P.crouch&&l>.1;const sp=(P.crouch?.95:P.run?3.35:1.85),s=Math.sin(P.yaw),c=Math.cos(P.yaw);P.vx=damp(P.vx||0,(ix*c+iz*s)*sp,11,dt);P.vz=damp(P.vz||0,(iz*c-ix*s)*sp,11,dt);
 if(!b){const ox=P.x,oz=P.z;P.x+=P.vx*dt;P.z+=P.vz*dt;collide(P,.24);const d=Math.hypot(P.x-ox,P.z-oz);P.step+=d;P.spd=d/dt;P.bob+=d*(P.run?4.2:4.9);if(P.step>(P.run?1.05:.78)){P.step=0;play('step'+(1+Math.random()*6|0),P.crouch?.05:P.run?.55:.2,rnd(.94,1.08));if(P.run)noise(P.x,P.z,11,6.5);else if(!P.crouch)noise(P.x,P.z,3,1.6)}}else P.spd=0;
 // breath
 P.gasp-=dt;const wants=b&&(K.Space||P.th)&&P.gasp<=0;if(wants&&!P.hold)hiss(0,.35,1500,.08);P.hold=!!wants;P.air=clamp(P.air+(P.hold?-dt/6.6:dt/3.2));if(P.hold&&P.air<=0){P.hold=false;P.gasp=1.6;hiss(0,.6,1300,.4);msg('You gasped','',2);if(N.st==='check'&&N.bed===b&&N.chk&&N.chk<3){N.br=-9;N.bad.push('She heard you gasp')}else if(Math.hypot(P.x-N.x,P.z-N.z)<4)wake(18)}
 // bells
 if(G.phase==='free'&&!['hunt','rise','caught'].includes(N.st)){const pb=G.bell;G.bell-=dt;if(G.bell<=0&&!L.beds.some(q=>!q.used))G.bell=60;else if(G.bell<=0){G.phase='bell';G.bt=16;bellSnd();setTimeout(()=>mode==='play'&&say('patrol0',1),1700);msg('The bell. Bed check.','Get into a bed and match its chart.',5);if(N.st==='patrol')N.tgt={x:9.5,z:1.6},N.path=null}}
 if(G.phase==='bell')G.bt-=dt;
 if(G.boxT>0){G.boxT-=dt;X.cyl.rotation.x+=dt*3;X.mbl.intensity=.9+.15*Math.sin(time*9);if(G.boxT<=0)X.mbl.intensity=0}
 agnes(dt);
 // hold-to-use
 const t=N.st==='caught'||G.paper?null:target(),u=K.KeyE||P.te||P.tap;if(!t||!P.ht||P.ht.l!==t.l)P.hk=0;P.ht=t;if(u&&t&&!P.ul){P.hk+=dt;if(t.s&&Math.random()<dt*3)hiss(0,.12,rnd(500,1400),.05);if(P.hk>=t.hold){P.ul=true;P.hk=0;t.a()}}P.tap=false;if(!u){P.ul=false;P.hk=Math.max(0,P.hk-dt*4)}
 for(const k in L.mv){const m=L.mv[k];if(Math.abs(m.v-m.t)<.001)continue;m.t=damp(m.t,m.v,k.startsWith('Door')?2.4:5,dt);if(k.startsWith('Door'))m.g.rotation.y=m.t*(k==='DoorOffice'?1.5:k==='DoorStore'?-1.5:-1.2);else if(k.endsWith('door'))m.g.rotation.y=1.7*m.t;else m.g.position.copy(m.o).addScaledVector(m.dir,.2*m.t)}
 if(subT>0&&(subT-=dt)<=0)$('sub').style.opacity=0;if(msgT>0&&(msgT-=dt)<=0)$('msg').style.opacity=0;hud()}

let hs='';
function hud(){const h=`${(12+Math.floor(G.t/75)-1)%12+1}:${String(Math.floor(G.t%75/75*60)).padStart(2,'0')} AM`,o=objective(),left=Math.max(0,Math.ceil(G.phase==='bell'?G.bt:G.bell)),bl=N.st==='hunt'||N.st==='rise'?P.bed?'She is awake. Stay in bed.':'She is awake. Run and hide.':G.phase==='free'?`Bed check in ${left>59?'1:'+String(left-60).padStart(2,'0'):left+' s'}`:G.phase==='bell'?left?`She starts her round in ${left} s`:'She is about to start her round':'She is checking the beds';
 const t=P.ht,k=[h,o,bl,G.got.join(),N.tag,Math.round(N.wake),t&&t.l,P.hk.toFixed(2),P.post,P.bed&&P.bed.lamp,Math.round(P.air*40),G.box,P.crouch,P.torch,P.tr,P.hold].join('|');if(k===hs)return;hs=k;
 $('clk').textContent=h;$('obj').textContent=o;$('bell').textContent=bl;$('bell').classList.toggle('now',G.phase!=='free'||left<=15);G.got.forEach((g,i)=>$('p'+i).classList.toggle('got',!!g));
 $('agt').textContent=N.tag;const bar=$('agb').firstElementChild;bar.style.width=N.wake+'%';bar.style.background=N.wake>=75?'#e2503c':N.wake>=40?'#e8c25a':'#8fb3c4';
 $('use').innerHTML=t&&!(P.bed&&N.st==='check'&&N.bed===P.bed)?`<kbd>E</kbd>${t.l}<div id="ring" style="opacity:${P.hk>.02&&t.hold?1:0}"><i style="width:${t.hold?P.hk/t.hold*100:0}%"></i></div>`:'';$('dot').style.opacity=P.bed?0:t?1:.45;
 if(P.bed){$('sP').textContent=POST[P.post];$('sL').textContent='Lamp '+(P.bed.lamp?'on':'off');const a=$('air').firstElementChild;a.style.width=P.air*100+'%';a.style.background=P.air<.25?'#e2503c':'#8fc4d8'}
 $('hold').style.opacity=P.hold?1:0;$('bE').textContent=P.bed?'Get up':'Use';$('bC').classList.toggle('on',P.crouch);$('bR').classList.toggle('on',!!P.tr);$('bF').classList.toggle('on',P.torch);$('bB').classList.toggle('on',P.hold);$('bM').style.visibility=G.box?'visible':'hidden'}

/* ================================================================== frame */
const tq=new T.Quaternion(),e=new T.Euler(0,0,0,'YXZ'),off=new T.Vector3(),hp=new T.Vector3();let flT=0,fl=1,ty=0,tp=0,aY=0,aP=0,fil=1;const pa_=[0,0,0],pb_=[0,0,0];
const fp=new T.Vector3(),fc=new T.Vector3(),ft_=new T.Vector3(),hq=new T.Quaternion(),pq=new T.Quaternion(),hm=new T.Matrix4(),UP=new T.Vector3(0,1,0);
// where her face is, and the yaw and pitch from a point to it
function faceAt(o){N.eL.getWorldPosition(o);N.eR.getWorldPosition(hp);o.add(hp).multiplyScalar(.5);o.y-=.028;return o}
function aim(x,y,z){if(N.fk<.02)faceAt(fc);aY=Math.atan2(x-fc.x,z-fc.z);aP=Math.atan2(fc.y-y,Math.hypot(fc.x-x,fc.z-z))}
// bed check and catch: slide her so the face stops a hand's width from the camera, and turn the head to look at it
function loom(dt){const b=P.bed,c=N.st==='caught',bed=b&&N.st==='check'&&N.bed===b,k=c?1:!bed||N.chk<1?0:N.chk===1?clamp(N.t/1.3):N.chk===2?1:N.bad.length||N.t>1.6?0:1;
 N.fk=damp(N.fk,k*k*(3-2*k),c?16:7,dt);N.o.position.set(N.x,0,N.z).add(N.of);stare();
 if(k>0){N.o.updateMatrixWorld(true);faceAt(fc);const s=b?b.d:1;
  if(c){const d=mix(.55,.175,clamp(N.t/.3)),h=Math.max(.01,Math.hypot(N.x-cam.position.x,N.z-cam.position.z)),q=b?.5:0;ft_.set(cam.position.x+(N.x-cam.position.x)/h*d*Math.cos(q),cam.position.y+Math.sin(q)*d-.02,cam.position.z+(N.z-cam.position.z)/h*d*Math.cos(q))}
  else{const[a,q,d]=P.post==='left'?[.12,.3,.2]:P.post==='right'?[2.3,.95,.24]:[.5,.95,.17];ft_.set(cam.position.x+s*Math.cos(a)*Math.cos(q)*d,cam.position.y+Math.sin(q)*d,cam.position.z+s*Math.sin(a)*Math.cos(q)*d)}
  ft_.sub(fc).multiplyScalar(c?1-Math.exp(-20*dt):N.fk*(1-Math.exp(-7*dt)));N.of.add(ft_);fc.add(ft_)}else N.of.multiplyScalar(Math.exp(-3*dt));
 N.o.position.set(N.x,0,N.z).add(N.of)}
function stare(){for(const[b,r]of N.er)b.quaternion.copy(r);if(N.fk<.01)return;N.o.updateMatrixWorld(true);faceAt(fp);hm.lookAt(cam.position,fp,UP);hq.setFromRotationMatrix(hm);
 pq.setFromAxisAngle(ft_.set(0,0,1),Math.sin(time*.8)*.13);hq.multiply(pq).multiply(N.hq);N.head.parent.getWorldQuaternion(pq).invert();hq.premultiply(pq);N.head.quaternion.slerp(hq,N.fk*(N.st==='caught'?1:.9));N.head.updateWorldMatrix(false,true);
 for(const[b]of N.er){b.getWorldPosition(fp);hm.lookAt(cam.position,fp,UP);hq.setFromRotationMatrix(hm).multiply(N.eq);hq.premultiply(b.parent.getWorldQuaternion(pq).invert());b.quaternion.slerp(hq,N.fk)}}
function view(dt){const b=P.bed;let y=P.yaw,p=P.pitch,r=0,ex=P.x,ez=P.z,ey;
 if(b){const side=P.post==='left'?1:P.post==='right'?-1:0;y=(b.d>0?Math.PI:0)+side*1.35+P.lx;p=(side?.12:.42)+P.ly;r=-side*.62;ey=.88;
  if(N.fk>.01&&N.st==='check'){const k=N.fk*(side<0?.7:1);aim(ex,ey,ez);y+=angd(y,aY)*k;p=mix(p,aP,k);r*=1-.55*N.fk}}
 else ey=P.crouch?.95:1.62;
 if(N.st==='caught'){aim(ex,P.eye,ez);y=aY;p=aP;r=Math.sin(time*46)*.02}
 const q=b||N.st==='caught'?7:60;P.cy=(P.cy??y)+angd(P.cy??y,y)*(1-Math.exp(-q*dt));P.cp=damp(P.cp??p,p,q,dt);P.cr=damp(P.cr||0,r,6,dt);P.eye=damp(P.eye,ey,b?5:9,dt);
 const m=clamp(P.spd/2),bx=Math.cos(P.bob)*.018*m,by=Math.abs(Math.sin(P.bob))*.034*m;P.ex=damp(P.ex??ex,ex,b?6:40,dt);P.ez=damp(P.ez??ez,ez,b?6:40,dt);if(Math.hypot(P.ex-ex,P.ez-ez)>3){P.ex=ex;P.ez=ez}
 cam.position.set(P.ex+bx*Math.cos(P.cy),P.eye-by+Math.sin(time*1.3)*.004,P.ez-bx*Math.sin(P.cy));cam.rotation.set(P.cp,P.cy,P.cr+bx*.25);cam.updateMatrixWorld();
 // torch lags behind the head a little
 ty+=angd(ty,P.cy)*(1-Math.exp(-13*dt));tp=damp(tp,P.cp,13,dt);const on=P.torch&&!b&&N.st!=='caught';off.set(.2,-.2,-.12).applyQuaternion(cam.quaternion);X.torch.position.copy(cam.position).add(off);e.set(tp-.02+by*.3,ty+.012+bx*.4,0);tq.setFromEuler(e);fv.set(0,0,-1).applyQuaternion(tq);X.torch.target.position.copy(X.torch.position).addScaledVector(fv,5);
 const near=clamp(1-Math.hypot(P.x-N.x,P.z-N.z)/4)*(N.wake>=40?1:.35),fk=near>.1&&Math.sin(time*37)*Math.sin(time*23.3)>1-near*.7?.35:1;X.torch.intensity=(on?19:0)*fk;X.spill.intensity=on?.32*fk:0;X.spill.position.copy(X.torch.position).addScaledVector(fv,.45);X.hand.visible=on;X.hand.position.set(X.hx+bx,-.275-by*.5,-.46);X.hand.rotation.set(angd(cam.rotation.x,tp)+.05,angd(P.cy,ty)+.06,0);
 if(X.torch.shadow.map||quality)X.torch.shadow.autoUpdate=on;
 const du=X.dust.material.uniforms;du.t.value=time;du.o.value.copy(cam.position);du.tp.value.copy(X.torch.position);du.td.value.copy(fv);du.on.value=on?fk:0;X.beam.uniforms.t.value=time;
 fil=damp(fil,on?0:1,on?4:.9,dt);U.uFill.value.set(.38,.56,.82).multiplyScalar(mix(.007,.02,fil));
 // failing tube and store bulb
 if((flT-=dt)<0){flT=Math.random()<.35?rnd(.03,.09):rnd(.3,2.6);fl=flT<.1?rnd(.05,.4):rnd(.86,1)}const f=U.uFlick.value=damp(U.uFlick.value,fl,40,dt);X.t1.material.color.setRGB(.75,1,.86).multiplyScalar(.12+2.1*f);X.g1.material.opacity=.36*f;X.sb.material.color.setRGB(1,.62,.3).multiplyScalar(.3+2.7*f);X.sg.material.opacity=.45*f;
 // bedside lamps: the two nearest lit ones get a real light
 let l0=null,l1=null,m0=1e9,m1=1e9;for(const q of L.beds){if(!q.lamp)continue;const d=(q.x-P.x)**2+(q.z-P.z)**2;if(d<m0){l1=l0;m1=m0;l0=q;m0=d}else if(d<m1){l1=q;m1=d}}X.lamp.forEach((l,i)=>{const q=i?l1:l0;l.intensity=q?1.5*(1+.05*Math.sin(time*11+i)*Math.sin(time*7.3)):0;if(q)l.position.set(q.fl.position.x+.05*q.d,.98,q.fl.position.z+.05*q.d)});for(const q of L.beds){q.fl.visible=q.lamp;q.gl.material.opacity=q.lamp?quality===2?.2:.5:0}
 // light her with the baked probes around her
 const rm=roomOf(N.x,N.z);let sw=0;const a=pa_.fill(0),c=pb_.fill(0);for(const q of L.probes){const d=Math.hypot(q[0]-N.x,q[1]-N.z);if(d>1.6||(q.rm??=roomOf(q[0],q[1]))!==rm)continue;const w=1/(d*d+.08);sw+=w;for(let i=0;i<3;i++){a[i]+=q[2+i]*w;c[i]+=q[5+i]*w}}if(sw){N.u.uPA.value.lerp(tv.set(...a).divideScalar(sw),1-Math.exp(-5*dt));N.u.uPB.value.lerp(tv.set(...c).divideScalar(sw),1-Math.exp(-5*dt))}
 // a breath of light on her face when she is this close; shares the torch spill, which is off by then
 X.ei=N.st==='check'&&N.chk>0&&P.bed===N.bed||N.st==='caught'?damp(X.ei,N.st==='caught'?.34:.085,6,dt):damp(X.ei,0,4,dt);if(!on&&X.ei>.002){X.spill.color.setHex(0x9fb6c8);X.spill.intensity=X.ei;X.spill.position.copy(cam.position);X.spill.position.y+=.05}else X.spill.color.setHex(0xffe2b8);
 N.mix.update(dt);for(const l of N.lid)l.b.quaternion.slerpQuaternions(l.a,l.s,N.st==='caught'?-.45*N.fk:N.eyeC**2.2);loom(dt);
 G.fade=damp(G.fade||0,0,.9,dt);$('lid').style.opacity=G.fade;
 if(A.x){const l=A.x.listener,on=mode==='play',lean=N.st==='check'&&N.bed===b&&b&&N.chk>=1&&N.chk<3,hunt=N.st==='hunt'||N.st==='rise',d=Math.hypot(P.x-N.x,P.z-N.z);cam.getWorldDirection(fv);
  if(l.positionX){l.positionX.value=cam.position.x;l.positionY.value=cam.position.y;l.positionZ.value=cam.position.z;l.forwardX.value=fv.x;l.forwardY.value=fv.y;l.forwardZ.value=fv.z}else{l.setPosition(cam.position.x,cam.position.y,cam.position.z);l.setOrientation(fv.x,fv.y,fv.z,0,1,0)}
  if(N.head)N.head.getWorldPosition(hp);else hp.set(N.x,1.4,N.z);at3(A.np,hp.x,hp.y,hp.z);at3(A.vp,hp.x,hp.y,hp.z);
  // walls and rooms, a few times a second
  if((A.wt=(A.wt||0)-dt)<0){A.wt=.25;const c=N.st==='caught'||lean||los();to(A.nl.frequency,c?16000:620,.1);to(A.vl.frequency,c?16000:2300,.1);to(A.tl.frequency,L.walls.some(w=>seg(8.5,1.6,P.x,P.z,w))?700:9000,.1);
   const rm=A.rm=mode==='menu'?'ward':roomOf(P.x,P.z),k=rm==='corridor';to(A.aw.gain,k?.25:1,.5);to(A.ac.gain,k?1:rm==='ward'?.22:.12,.5);to(A.rv.gain,k?1.25:rm==='ward'?.8:.45,.3)}
  // everything steps back for her voice, and for the moment she leans in
  const talk=A.x.currentTime<A.vEnd;to(A.dk.gain,talk?.3:N.st==='caught'?.2:lean?.4:1,talk?.07:.3);
  if(A.mg)to(A.mg.gain,on?N.st==='hunt'?.2:.04:mode==='menu'?.07:.03,N.st==='hunt'?.4:1.2);
  // tube: louder when it is lit, a tick when it strikes again
  const f=U.uFlick.value;to(A.tb.gain,(.025+.075*f)*(f<.5?1.5:1),.015);if(f>.7&&A.fk<.5&&on)for(const t of[0,.03])hiss(t,.012,3300,.12,2,A.tp);if(f<.5||f>.7)A.fk=f;
  // her breath. asleep: slow, with a snore in it. at the bed: close, wet, slower. hunting: fast and hoarse
  A.bp+=dt*(hunt?.95:lean?.3:N.wake>=40?.36:.26);const u=A.bp%1,inh=u<.4,env=inh?Math.sin(u/.4*Math.PI)**1.5*.65:u<.92?Math.sin(((u-.4)/.52)**.6*Math.PI):0,bv=!on||talk||N.st==='caught'?0:lean?.62:hunt?.5:.24;
  to(A.br.gain,env*bv,.03);to(A.ra.gain,env*bv*(lean?1.6:hunt?.9:inh?.9:.25),.03);to(A.bf.frequency,(hunt?900:lean?520:560)*(inh?1.25:.9),.05);to(A.bg.frequency,(hunt?2400:lean?1750:1500)*(inh?1.2:.9),.05);to(A.lf.frequency,hunt?41:lean?21:27,.1);
  // the player: heart, breath held, let go, or lost
  const dr=Math.max(clamp(1-d/7)*(.35+N.wake/100),hunt?.9:0,P.hold?.6:0);X.hb=(X.hb||0)-dt;if(on&&dr>.15&&X.hb<0&&N.st!=='caught'){X.hb=mix(1.1,.42,clamp(dr));heart(talk?dr*.45:dr)}
  if(on&&!!P.hold!==!!A.ho){A.ho=P.hold;if(P.hold)breathIn();else if(P.gasp>1)gasp();else if(b)breathOut(.09)}
  if(on&&N.st!==A.st){if(N.st==='caught')scare();A.st=N.st}
  if(A.lg&&(!on&&mode!=='pause'||G.boxT<=0||N.st==='caught'))hushLul();
  if(on&&(A.ev-=dt)<0){A.ev=rnd(9,24);if(!hunt&&!lean&&N.st!=='caught'&&!talk)far()}}}
let last=0,ft=[],qT=0;
function frame(now){requestAnimationFrame(frame);const dt=clamp((now-last)/1000||.016,.001,.05),raw=now-last;last=now;if(window.NR2&&NR2.stop)return;
 if(mode==='play')tick(dt);else time+=dt;if(mode==='menu')menuCam(dt);else view(dt);draw();
 if(autoQ&&mode==='play'&&!document.hidden){ft.push(raw);if((qT+=raw)>3500){ft.sort((a,b)=>a-b);const m=ft[ft.length>>1];if(m>27&&quality>0)setQ(quality-1);ft=[];qT=0}}}
function draw(){if(quality===2&&comp)comp.render();else ren.render(scene,cam)}
function menuCam(dt){N.x=7.05;N.z=-3.36;N.yaw=-1.33;N.o.rotation.y=N.yaw;N.eyeC=damp(N.eyeC??1,time%13>11.2?0:1,time%13>11.2?9:5,dt);P.x=5.1;P.z=-2.9;P.torch=true;P.crouch=false;P.spd=0;P.bed=null;P.yaw=-1.34+.47*clamp(cam.aspect/1.7)+Math.sin(time*.23)*.03;P.pitch=-.05;N.st='patrol';N.wake=0;view(dt);
 // she stands to the right of the title, so the beam is turned onto her
 X.hand.visible=false;X.torch.intensity=7.5;X.torch.target.position.set(N.x+.1,1.3,N.z);X.dust.material.uniforms.td.value.copy(X.torch.target.position).sub(X.torch.position).normalize()}

/* ================================================================== controls */
let sens=1;
function press(c){if(mode!=='play')return;if(G.paper){if(c==='KeyE'||c==='Escape'){shutPaper();P.ul=true}return}if(c==='KeyE')P.tap=true;if(c==='KeyC'||c==='ControlLeft')P.crouch=!P.crouch&&!P.bed;if(c==='KeyF')P.torch=!P.torch,tone(1500,0,.03,.1,'square');if(c==='KeyM')musicBox();if(c==='KeyL')lamp();if(P.bed&&c==='KeyA')turn(1);if(P.bed&&c==='KeyD')turn(-1)}
const AR={ArrowUp:'KeyW',ArrowDown:'KeyS',ArrowLeft:'KeyA',ArrowRight:'KeyD'};
addEventListener('keydown',ev=>{const c=AR[ev.code]||ev.code;if(mode==='play'&&['Space','KeyW','KeyA','KeyS','KeyD'].includes(c))ev.preventDefault();if(ev.repeat)return;K[c]=true;if(c==='KeyP'||c==='Escape'&&!G.paper){if(mode==='play')pause();return}press(c)});addEventListener('keyup',ev=>{K[AR[ev.code]||ev.code]=false});
// let go of everything: used whenever a finger or key could be lost (pause, blur, turning the phone)
const tc={},held={};function drop(){for(const k in K)K[k]=false;for(const k in tc)delete tc[k];for(const k in held){held[k]();delete held[k]}P.mx=P.mz=0;P.te=P.th=P.tr=false;$('stick').firstElementChild.style.transform=''}
window.NR_DROP=drop;addEventListener('blur',drop);addEventListener('orientationchange',drop);
const look=(dx,dy,k)=>{if(N.st==='caught'||G.paper)return;if(P.bed){P.lx=clamp(P.lx-dx*k,-.45,.45);P.ly=clamp(P.ly-dy*k,-.35,.5)}else{P.yaw-=dx*k;P.pitch=clamp(P.pitch-dy*k,-1.35,1.35)}};
addEventListener('mousemove',ev=>{if(mode==='play'&&document.pointerLockElement)look(ev.movementX,ev.movementY,.0021*sens)});
// mouse look: the browser refuses to lock again right after Esc, so keep asking for a moment
let freed=false,tries=0;const ask=()=>{if(TOUCH||mode!=='play'||G.paper||document.pointerLockElement)return;try{const p=$('c').requestPointerLock();p&&p.catch&&p.catch(()=>{})}catch(_){}},lock=()=>{tries=5;ask()},unlock=()=>{if(document.pointerLockElement){freed=true;document.exitPointerLock()}};
document.addEventListener('pointerlockerror',()=>{if(tries-->0)setTimeout(ask,400)});
$('c').addEventListener('click',()=>{if(mode==='play'&&!document.pointerLockElement)lock()});document.addEventListener('pointerlockchange',()=>{if(document.pointerLockElement){if(mode!=='play'||G.paper)unlock();return}if(freed){freed=false;ask();return}if(mode==='play'&&!TOUCH&&!G.paper)pause()});
// a chart frees the mouse so it can be clicked away, then takes it back
let po=false,pt=0;new MutationObserver(()=>{const on=$('chart').classList.contains('on');if(on===po)return;po=on;if(on){pt=performance.now();unlock();if(!TOUCH)$('cx')?.focus({preventScroll:true,focusVisible:false})}else{document.activeElement?.blur();lock()}}).observe($('chart'),{attributes:true,attributeFilter:['class']});
$('chart').addEventListener('click',ev=>{if(ev.target===$('chart')&&performance.now()-pt>300)shutPaper()});
new MutationObserver(()=>B.classList.toggle('msgon',+$('msg').style.opacity>0)).observe($('msg'),{attributes:true,attributeFilter:['style']});
$('c').addEventListener('touchstart',ev=>{ev.preventDefault();for(const t of ev.changedTouches){const s=t.clientX<innerWidth*.42&&!P.bed&&!Object.values(tc).some(q=>q.s);tc[t.identifier]={s,x:t.clientX,y:t.clientY,ox:t.clientX,oy:t.clientY}}},{passive:false});
$('c').addEventListener('touchmove',ev=>{ev.preventDefault();for(const t of ev.changedTouches){const q=tc[t.identifier];if(!q)continue;if(q.s&&P.bed){q.s=false;q.x=t.clientX;q.y=t.clientY;P.mx=P.mz=0}if(q.s){let dx=(t.clientX-q.ox)/46,dy=(t.clientY-q.oy)/46;const l=Math.hypot(dx,dy);if(l>1){dx/=l;dy/=l}P.mx=dx;P.mz=dy;$('stick').firstElementChild.style.transform=`translate(${dx*36}px,${dy*36}px)`}else{look(t.clientX-q.x,t.clientY-q.y,.0052*sens);q.x=t.clientX;q.y=t.clientY}}},{passive:false});
const te=ev=>{for(const t of ev.changedTouches){const q=tc[t.identifier];if(q&&q.s){P.mx=P.mz=0;$('stick').firstElementChild.style.transform=''}delete tc[t.identifier]}};$('c').addEventListener('touchend',te);$('c').addEventListener('touchcancel',te);
const btn=(id,d,u)=>{const b=$(id);b.addEventListener('pointerdown',ev=>{ev.preventDefault();try{b.setPointerCapture(ev.pointerId)}catch(_){}if(u)held[ev.pointerId]=u;d()});b.addEventListener('lostpointercapture',up)},up=ev=>{const u=held[ev.pointerId];if(u){delete held[ev.pointerId];u()}};for(const k of['pointerup','pointercancel'])addEventListener(k,up,true);
btn('bE',()=>P.te=P.tap=true,()=>P.te=false);btn('bC',()=>press('KeyC'));btn('bR',()=>P.tr=!P.tr);btn('bF',()=>press('KeyF'));btn('bM',()=>press('KeyM'));btn('bL',()=>press('KeyL'));btn('bT1',()=>turn(1));btn('bT2',()=>turn(-1));btn('bB',()=>P.th=true,()=>P.th=false);
addEventListener('contextmenu',ev=>ev.preventDefault());
function show(id){for(const s of document.querySelectorAll('.scr'))s.classList.toggle('on',s.id===id);document.activeElement?.blur();if(id&&!TOUCH)$(id).querySelector('.go')?.focus({preventScroll:true,focusVisible:false})}
function begin(){audio();drop();shutPaper();B.classList.remove('inbed');reset();P.ex=P.ez=P.cy=undefined;mode='play';show('');B.classList.add('play');lock();last=performance.now();msg('Ward 13','Three papers get you out. Start by reading a chart.',6);qT=0;ft=[]}
function pause(){mode='pause';show('pause');B.classList.remove('play');drop();unlock();A.x&&A.x.suspend()}
function resume(){A.x&&A.x.resume();mode='play';show('');B.classList.add('play');lock()}
$('play').onclick=()=>{audio();if(localStorage.getItem('nr2-seen'))begin();else show('help')};$('how').onclick=()=>show('help');$('helpBack').onclick=()=>{show('start')};addEventListener('keydown',ev=>{if(ev.code==='Escape'&&$('help').classList.contains('on'))show('start')});$('helpGo').onclick=()=>{if($('play').disabled)return;try{localStorage.setItem('nr2-seen','1')}catch(_){}begin()};$('resume').onclick=resume;$('restart').onclick=()=>{A.x&&A.x.resume();begin()};$('again').onclick=begin;$('pz').onclick=pause;
for(const b of document.querySelectorAll('.muBtn'))b.onclick=()=>{A.on=!A.on;B.classList.toggle('mu',!A.on);for(const q of document.querySelectorAll('.muBtn'))q.setAttribute('aria-label',A.on?'Turn sound off':'Turn sound on');if(A.m)A.m.gain.value=A.on?.9:0};
$('sens').oninput=ev=>sens=+ev.target.value;$('qs').onchange=ev=>{autoQ=ev.target.value==='auto';setQ(autoQ?(TOUCH?1:2):+ev.target.value)};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&mode==='play')pause()});addEventListener('resize',()=>ren&&resize());

// full screen, as in the live game: played sideways, it is the page around the frame that fills the screen
const INNER=Q.has('inner')&&parent!==window,FSD=INNER?parent.document:document,fsEl=()=>FSD.fullscreenElement||FSD.webkitFullscreenElement;if(!(FSD.fullscreenEnabled||FSD.webkitFullscreenEnabled))B.classList.add('nofs');
for(const b of document.querySelectorAll('.fsBtn'))b.onclick=()=>{const el=FSD.documentElement;try{const r=fsEl()?(FSD.exitFullscreen||FSD.webkitExitFullscreen).call(FSD):(el.requestFullscreen||el.webkitRequestFullscreen).call(el);r?.catch?.(()=>{})}catch(_){}};
for(const k of['fullscreenchange','webkitfullscreenchange'])FSD.addEventListener(k,()=>{const on=!!fsEl();B.classList.toggle('fs',on);for(const b of document.querySelectorAll('.fsBtn'))b.setAttribute('aria-label',on?'Exit full screen':'Full screen');setTimeout(()=>ren&&resize(),50)});
// change your mind about playing sideways, from the start screen
if(TOUCH){const PM=matchMedia('(orientation:portrait)'),s=()=>B.classList.toggle('canside',INNER||PM.matches&&parent===window);s();PM.addEventListener?.('change',s);if(INNER)$('side').textContent='Play upright';$('side').onclick=()=>{try{localStorage.setItem('nr-sideways',INNER?'0':'1')}catch(_){}(INNER?parent:window).location.reload()}}
async function go2(){if(TOUCH)B.classList.add('touch');quality=Q.has('q')?+Q.get('q'):TOUCH?1:2;if(Q.has('q'))autoQ=false;
 try{await build()}catch(er){console.error(er);$('play').textContent=$('helpGo').textContent='Could not load. Refresh to try again.';return}
 reset();resize();$('play').disabled=false;$('play').textContent='Play';$('helpGo').disabled=false;$('helpGo').textContent='Start the night';if(!TOUCH)$('play').focus({preventScroll:true,focusVisible:false});window.NR2={G,P,N,L,X,K,tick,view,draw,begin,setQ,path,chart,enterBed,leaveBed,turn,lamp,musicBox,noise,wake,objective,interact,clear,los,get mode(){return mode},get quality(){return quality},get ren(){return ren},cam,scene};requestAnimationFrame(frame)}
window.NR_GO=go2;if(!window.NR_HOLD)go2();
