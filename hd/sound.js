// Night Rounds sound. No dependencies. Files are built by tools/audio/make.py.
// const S=makeSound(); S.init(muted) on the first tap; S.listener(...) and S.update(...) every frame.
const BASE=new URL('../assets/hd/audio/',import.meta.url),PAD=.15;// loops carry .15 s of themselves at both ends, so mp3 padding never lands inside the loop
const CHASE=13.714285714285714;
const rnd=(a,b)=>a+Math.random()*(b-a),clamp=(v,a=0,b=1)=>v<a?a:v>b?b:v,num=(v,d)=>Number.isFinite(v)?v:d;
export function makeSound(opt={}){
 const A={ctx:null,buf:{},loop:{},len:{},off:{},words:{},cur:null,curEnd:0,muted:false,ready:false,missing:[]},L={x:0,y:1.6,z:0,fx:0,fz:-1},her={x:0,z:0,wall:false,state:'patrol',D:99},last={},bags={};
 let c,hidden=false,pend=null,slamAt=-9,shotT=rnd(14,30),boxT=90,humT=rnd(20,45),wetT=2,earT=rnd(25,50),menuT=1.5,tubeT=-99,hb={v:0,t:-9,gap:1,n:0},foot=0,quiet=0,mode='menu',room='';
 const now=()=>c.currentTime,G=(v,to)=>{const g=c.createGain();g.gain.value=v;if(to)g.connect(to);return g},ease=(p,v,t=.3)=>{if(p._v===v&&p._t===t)return;p._v=v;p._t=t;p.setTargetAtTime(v,now(),t)};
 const setPos=(p,x,y,z)=>{if(p.positionX){const t=now();p.positionX.setValueAtTime(x,t);p.positionY.setValueAtTime(y,t);p.positionZ.setValueAtTime(z,t)}else p.setPosition(x,y,z)};
 const panner=(ref,roll,to)=>{const p=c.createPanner();p.panningModel='HRTF';p.distanceModel='inverse';p.refDistance=ref;p.rolloffFactor=roll;p.maxDistance=60;p.connect(to);return p};
 const lowpass=(f,to)=>{const b=c.createBiquadFilter();b.type='lowpass';b.frequency.value=f;b.Q.value=.4;b.connect(to);return b};
 function graph(){
  // everything > glue compressor > fast limiter > soft ceiling (-1.2 dBFS, cannot be passed) > mute > out
  A.master=G(A.muted?0:1,c.destination);const clip=c.createWaveShaper(),n=4097,k=new Float32Array(n),top=.87,knee=.62;
  for(let i=0;i<n;i++){const x=(i/(n-1)*2-1)*2,a=Math.abs(x);k[i]=Math.sign(x)*(a<knee?a:knee+(top-knee)*Math.tanh((a-knee)/(top-knee)))}clip.curve=k;clip.connect(A.master);
  const half=G(.5,clip),lim=c.createDynamicsCompressor(),gl=c.createDynamicsCompressor();const set=(d,o)=>{for(const q in o)d[q].value=o[q]};
  set(lim,{threshold:-6,ratio:20,knee:3,attack:.001,release:.09});set(gl,{threshold:-12,ratio:2,knee:12,attack:.006,release:.22});lim.connect(half);gl.connect(lim);A.end=G(1,gl);A.gl=gl;A.mix=G(.95,A.end);A.top=G(.9,gl);
  A.duck=G(1,A.mix);A.music=G(1,A.duck);A.fx=G(1,A.mix);A.voice=G(.95,A.mix);
  A.rv=G(1);A.ward=G(0,A.fx);A.corr=G(0,A.fx);
  // the two panners only say where from; how loud is set in listener() by how far the sound really has to travel
  // her: steps and creaks from the floor, voice and breath from her mouth, all behind one "wall" filter
  A.stepF=lowpass(12000,A.stepG=G(1,A.fx));A.stepG.connect(A.rvS=G(.32,A.rv));A.pan=panner(1.5,0,A.stepF);A.voiceF=lowpass(16000,A.voiceG=G(1,A.voice));A.voiceG.connect(A.rvV=G(.17,A.rv));A.vpan=panner(2,0,A.voiceF);
  const vc=c.createDynamicsCompressor();set(vc,{threshold:-22,ratio:3,knee:8,attack:.004,release:.18});vc.connect(A.vpan);A.mouth=vc;
  A.g={breath:G(0,A.fx),chase:G(0,A.music)};A.hF=lowpass(420,A.fx)}
 // loading
 const get=u=>fetch(new URL(u,BASE)).then(r=>{if(!r.ok)throw r.status;return r.arrayBuffer()}),dec=ab=>new Promise((y,n)=>{const p=c.decodeAudioData(ab,y,n);if(p&&p.catch)p.catch(n)});
 // the only two loops in the game: chase music and your own breath. Each is started when needed and stopped when faded out, so nothing runs in the background
 const loopTo=(k,v,len,tin,tout)=>{const g=A.g[k].gain,on=A.loop[k];if(v>0&&!on&&A.buf[k]){const s=c.createBufferSource();s.buffer=A.buf[k];s.loop=true;s.loopStart=PAD;s.loopEnd=Math.min(PAD+(len||A.len[k]),s.buffer.duration);s.connect(A.g[k]);s.start(0,PAD);A.loop[k]=s}
  if(v>0||on)ease(g,v,v>0?tin:tout);if(v>0)A.off[k]=0;else if(on){A.off[k]=A.off[k]||now();if(now()-A.off[k]>tout*7){cut(on,0);delete A.loop[k]}}};
 // on phones (opt.lean) the voice and the long, rare sounds stay packed: each is unpacked when it is about to play, and the ones not
 // heard for a while are let go. Unpacked all at once they are 200 MB, and a phone closes a page that holds that much
 const RARE=/^(pipe|groan|musicbox|fardoor|win|drip|trolley|glitch)/,LEAN=24e6,BR=[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320],raw=A.raw={},lru=[];let held=0;
 const have=k=>!!(A.buf[k]||raw[k]),dur=k=>A.buf[k]?A.buf[k].duration:raw[k]?raw[k].d:0,mb=b=>b.length*b.numberOfChannels*4;
 const keep=(k,b)=>{const u=new Uint8Array(b);let i=0;while(i<u.length-4&&!(u[i]===255&&(u[i+1]&224)===224))i++;raw[k]={b,d:Math.max(.05,b.byteLength*8/((BR[u[i+2]>>4]||48)*1e3)-.05)}};
 const used=k=>{const i=lru.indexOf(k);if(i>=0){lru.splice(i,1);lru.push(k)}};
 const need=k=>{if(A.buf[k]||!raw[k]){used(k);return Promise.resolve()}const r=raw[k];return r.p=r.p||dec(r.b.slice(0)).then(b=>{A.buf[k]=b;r.d=b.duration;r.p=null;lru.push(k);held+=mb(b);while(held>LEAN&&lru.length>4){const o=lru.shift();held-=mb(A.buf[o]);delete A.buf[o]}},()=>{r.p=null;delete raw[k];A.missing.push(k)})};
 const pak=async(f,own)=>{try{const ab=await get(f),n=new DataView(ab).getUint32(0,true),ix=JSON.parse(new TextDecoder().decode(new Uint8Array(ab,4,n))),q=Object.keys(ix);
   if(own)q.sort((a,b)=>b.startsWith('ir_')-a.startsWith('ir_'));
   await Promise.all([0,1,2,3].map(async()=>{while(q.length){const k=q.shift(),[o,l,len]=ix[k];try{const b=ab.slice(4+n+o,4+n+o+l);if(opt.lean&&(f==='voice.pak'||RARE.test(k)))keep(k,b);else A.buf[k]=await dec(b);if(own)own(k,len)}catch(e){A.missing.push(k)}}}))}catch(e){A.missing.push(f)}};
 const fxIn=(k,len)=>{if(k==='ir_ward'||k==='ir_corridor'){const v=c.createConvolver();v.buffer=A.buf[k];A.rv.connect(v);v.connect(k==='ir_ward'?A.ward:A.corr)}
  else if(len)A.len[k]=len};
 const wake=()=>{if(c&&c.state!=='running'&&c.resume&&!opt.ctx)try{const p=c.resume();if(p&&p.catch)p.catch(()=>{})}catch(e){}};
 function init(muted){
  A.muted=!!muted;if(c){setMuted(A.muted);wake();return A.loading}
  try{if(navigator.audioSession)navigator.audioSession.type='playback'}catch(e){}
  try{c=A.ctx=opt.ctx||new (window.AudioContext||window.webkitAudioContext)();graph()}catch(e){c=A.ctx=null;return Promise.resolve()}
  wake();if(typeof document!=='undefined'&&!opt.ctx){for(const e of['pointerdown','touchend','keydown'])document.addEventListener(e,wake,{passive:true});document.addEventListener('visibilitychange',()=>{if(!document.hidden)wake()})}
  return A.loading=(async()=>{await pak('fx.pak',fxIn);await Promise.all([pak('voice.pak',(k,w)=>{if(Array.isArray(w))A.words[k]=w}),get('chase.mp3').then(dec).then(b=>A.buf.chase=b).catch(()=>A.missing.push('chase'))]);A.ready=true})()}
 function setMuted(b){A.muted=!!b;if(c){A.master.gain.setTargetAtTime(b?0:1,now(),.02);if(!b)wake()}}
 // the title music. It comes up slowly on the landing page, bends and sinks when the picture tears, and goes when a shift starts.
 // Kept as an mp3 and only unpacked while it is wanted: unpacked it is 19 MB
 const TITLE='assets/hd/audio/title.mp3',TITLE_LEN=17*3.159,NL=typeof window!=='undefined'&&window.NR_LOAD,bytes=NL&&!opt.ctx?NL.blob(TITLE).catch(()=>null):null,ti={s:null,want:false,lo:false,end:0};
 async function title(on){
  if(on===ti.want)return;ti.want=on;const t=now();
  if(!on){if(ti.s){const s=ti.s,g=ti.g;ti.s=null;g.gain.cancelScheduledValues(t);g.gain.setTargetAtTime(0,t,.55);cut(s,4);s.onended=()=>{g.disconnect();ti.f.disconnect()}}return}
  if(ti.lo)return;ti.lo=true;let b=null;try{const q=bytes&&await bytes;if(q)b=await dec(await q.arrayBuffer())}catch(e){A.missing.push('title')}ti.lo=false;if(!b||!ti.want||ti.s)return;
  const s=c.createBufferSource(),f=lowpass(16000,c.destination),g=G(0,A.end),n=now();f.disconnect();f.connect(g);s.buffer=b;s.loop=true;s.loopStart=PAD;s.loopEnd=Math.min(PAD+TITLE_LEN,b.duration);s.connect(f);s.start(n+.05,PAD);g.gain.setValueAtTime(0,n);g.gain.linearRampToValueAtTime(typeof document!=='undefined'&&document.hidden?0:TV,n+1.8);Object.assign(ti,{s,f,g})}
 const TV=.42,sink=(s,d)=>{if(!ti.s)return;const t=now(),p=ti.s.playbackRate,f=ti.f.frequency,g=ti.g.gain,e=t+d;ti.end=e;
  for(const[q,v,a,back,r]of[[p,1-.05*s,.05,1,.15],[f,4000-2200*s,.04,16000,.3],[g,TV*(1-.3*s),.04,TV,.5]]){q.cancelScheduledValues(t);q.setTargetAtTime(v,t,a);q.setTargetAtTime(back,e,r)}};
 if(typeof document!=='undefined'&&!opt.ctx)document.addEventListener('visibilitychange',()=>{if(ti.s){const t=now(),g=ti.g.gain;g.cancelScheduledValues(t);g.setTargetAtTime(document.hidden?0:TV,t,document.hidden?.15:.8)}});
 // one-shots
 function play(k,{g=1,rate=1,at=0,to,pos,y=1,rv=.12,pan=0,lp=0,soft=0,ref=1.6,roll=1.1}={}){
  if(!c||!have(k))return null;if(!A.buf[k]){const o=arguments[1],t=now();need(k).then(()=>{if(A.buf[k])play(k,{...o,at:Math.max(0,at-(now()-t))})});return null}used(k);
  const s=c.createBufferSource(),v=G(soft?0:g),t=now()+at,made=[v];if(soft){v.gain.setValueAtTime(0,t);v.gain.linearRampToValueAtTime(g,t+soft)}s.buffer=A.buf[k];s.playbackRate.value=rate;s.connect(v);let o=v;
  if(lp){const f=lowpass(lp,c.destination);f.disconnect();o.connect(f);o=f;made.push(f)}
  if(pos){const p=panner(ref,roll,to||A.fx);setPos(p,num(pos.x,L.x),num(pos.y,y),num(pos.z,L.z));o.connect(p);made.push(p)}else if(pan&&c.createStereoPanner){const p=c.createStereoPanner();p.pan.value=pan;p.connect(to||A.fx);o.connect(p);made.push(p)}else o.connect(to||A.fx);
  if(rv){const w=G(rv*(pos?.7:1),A.rv);o.connect(w);made.push(w)}
  s.onended=()=>made.forEach(n=>n.disconnect());s.start(t);return s}
 let hfoot=0,effort=0;const side=(k,f)=>{let i;do i=2*(Math.random()*5|0)+f;while(i===last[k+f]);last[k+f]=i;return k+i};
 const any=(k,n)=>{let i;do i=Math.random()*n|0;while(n>1&&i===last[k]);last[k]=i;return k+i},cut=(s,t=.05)=>{if(s)try{s.stop(now()+t)}catch(e){}},at=p=>p||{x:her.x,z:her.z};
 const duck=(v,d,a=.06,r=.45)=>{const p=A.duck.gain,t=now();p.cancelScheduledValues(t);p.setTargetAtTime(v,t,a);p.setTargetAtTime(1,t+d,r)};
 const sfx={
  // no two steps alike: 5 takes a foot, never the same one twice; each lands a little early or late, one foot slightly heavier, effort drifting over time
  step(run){foot^=1;effort=clamp(effort*.86+rnd(-.13,.13),-.3,.3);const p=foot?.12:-.12,at=rnd(0,run?.022:.045),k=(1+effort)*(foot?1:.92)*rnd(.74,1.18);play(side(run?'run':'walk',foot),{g:(run?.325:.205)*k,rate:rnd(.94,1.06)*(1+.06*effort),pan:p,rv:run?.13:.10,at,lp:run?rnd(3200,5600):rnd(2400,4200),soft:.004});
   if(Math.random()<.6)play(any('cloth',5),{g:(run?.06:.022)*rnd(.6,1.3),rate:rnd(.85,1.1),pan:-p,rv:0,at:at+rnd(.02,.12)})},
  mstep(chase){hfoot^=1;play(side(chase?'heelrun':'heel',hfoot),{g:(chase?2.6:2.2)*(hfoot?1:.9)*rnd(.86,1.1),rate:rnd(.95,1.05),to:A.pan,rv:0,at:rnd(0,.025)})},
  pick(){play(any('cloth',5),{g:.3});play('fuse_take',{g:.35,rate:1.25,at:.05})},
  flash(){play('stun',{g:.7})},
  click(){play('ui_click',{g:.5,to:A.top,rv:0})},ui(){play('ui',{g:.22,to:A.top,rate:rnd(.97,1.03),rv:0})},task(){play('task',{g:.36,rv:0})},
  deny(){play('deny',{g:.55,rate:rnd(.96,1.04)})},full(){play('full',{g:.6});play(any('cloth',5),{g:.22,at:.05})},
  heart(v=.6){v=clamp(num(v,.6),0,1.3);const t=now(),near=clamp((v-.35)/.9),target=near**1.25;hb.v=t-hb.t>3?target*.5:hb.v+(target-hb.v)*.45;if(hb.t>0&&t-hb.t<3)hb.gap=t-hb.t;hb.t=t;hb.n=0;beat(hb.v,1.15-near*.8)},
  sting(){duck(.45,.9);play(any('sting',3),{g:.78,rv:.1})},
  scare(){quiet=now()+2.6;duck(.12,2.2,.01,.8);play('scare',{g:.8,rv:.1});play(any('scream',3),{g:1.25,rate:rnd(.95,1.05),rv:.2});
   if(/^caught/.test(A.key||'')&&busy()){const k=A.key,g=A.kg;hush(.01);say_(k,g,1.05,.3)}
   // the catch burns out: everything fades between 2.6 and 3.2 s, the death screen is silent
   const e=A.end.gain;e.cancelScheduledValues(now());e.setValueAtTime(1,now());e.setTargetAtTime(0,now()+2.6,.17);A.ended=true},
  power(pos){play('gen_start',{g:.65,pos,ref:4,roll:.6,rv:.15})},
  grind(pos){const o={pos,ref:4,roll:.6,y:1.6};play('shutter',{g:.6,...o});cut(pend,0);pend=play('shutter_end',{g:1.1,at:6.9,...o});slamAt=now()+6.9},
  shutterEnd(pos){if(now()>=slamAt-.05&&now()<slamAt+1.5)return;if(now()<slamAt)cut(pend,0);slamAt=now();play('shutter_end',{g:1.1,pos,ref:4,roll:.6,y:1.6})},
  win(){quiet=now()+7;play('win',{g:.75,rv:0})},
  hide(kind){if(kind==='bed'){play(any('bed',2),{g:.6})}else{play(any('locker_open',2),{g:.42});play(any('locker_close',2),{g:.5,at:.62});play(any('cloth',5),{g:.35,at:.35})}},
  unhide(kind){if(kind==='bed')play(any('bed',2),{g:.5,rate:1.08});else{play(any('locker_open',2),{g:.5,rate:1.04});play(any('locker_close',2),{g:.28,rate:.94,at:.85});play(any('cloth',5),{g:.3,at:.3})}},
  creak(){play(any('creak',2),{g:1,rate:rnd(.93,1.06),to:A.pan,rv:0})},slam(){play(any('slam',2),{g:1.3,rate:rnd(.95,1.05),to:A.pan,rv:0})},
  snap(){play('snap',{g:.95,rate:rnd(.97,1.03),rv:.2});play('stun',{g:.55,at:.16})},
  rummage(pos){const o={pos,y:.9,ref:2};play('drawer_open',{g:.55,...o});play(any('rummage',4),{g:.42,at:.45,rate:rnd(.94,1.06),...o});play(any('rummage',4),{g:.2,at:1.4,rate:rnd(.86,.95),...o});play('drawer_close',{g:.5,at:2.38,...o})},
  empty(){play(any('drawer_bare',2),{g:.36})},found(){play('found',{g:.42,rv:.08})},
  fuseTake(){play('fuse_take',{g:.7,rate:rnd(.97,1.03)});play(any('cloth',5),{g:.2,at:.08})},fuseFit(n=1){play('fuse_fit'+(((num(n,1)-1)%3+3)%3|0),{g:1,rate:1+.03*(num(n,1)-1),rv:.2})},
  torch(on=true){play(on?'torch_on':'torch_off',{g:.4,rv:.04})},card(){play('card',{g:.6})},beep(ok=true){play(ok?'beep_ok':'beep_bad',{g:ok?.2:.26,rv:.14})},
  gate(pos){play('gate',{g:1.1,pos,y:1.5,ref:4,roll:.6,rv:.3})},tube(pos){if(now()-tubeT<20||pos&&Math.hypot(pos.x-L.x,pos.z-L.z)>9)return;tubeT=now();play(any('tube',3),{g:.35,rate:rnd(.95,1.07),pos,y:2.6,rv:.18})}};
 for(const k in sfx){const f=sfx[k];sfx[k]=(...a)=>{if(c)try{return f(...a)}catch(e){console.warn('sound',k,e)}}}// a sound must never stop the game
 // one heartbeat: S1 then S2. The gap between them shortens less than the pause after them, as in a real heart
 function beat(v,period){if(v<.015)return;const g=.62*v*rnd(.88,1.08),r=rnd(.96,1.04)+.05*v,sys=clamp(.36*Math.sqrt(period),.2,.36)*rnd(.95,1.05);play(any('lub',5),{g,rate:r,to:A.hF,rv:0,at:rnd(0,.02)});play(any('dub',5),{g:g*rnd(.55,.72),rate:r*rnd(.98,1.04),to:A.hF,rv:0,at:sys})}
 // her one mouth. Lines have a second, whispered take ("w"); she uses it more when she is close and you are hiding
 // The other one speaks through her: every line has a deep twin with the same timing. For a word or two both run together and the voice crosses over between words, then comes back.
 const HOT=/^(spot|chase|search|stun|caught)/,recent={};
 function plan(key,w){const n=w.length-1,O=[],end=i=>i>=n?99:w[i],add=(name,...p)=>{const q=p.filter(([a,b])=>a>=0&&b<=n&&b>a&&w[b]-w[a]>.22);if(q.length===p.length)O.push([name+JSON.stringify(q),name,q.map(([a,b])=>[a?w[a]:-1,end(b)])])};
  add('last',[n-1,n]);add('tail',[n-2,n]);add('tail3',[n-3,n]);for(let i=1;i<n-1;i++){add('mid',[i,i+1]);if(i+2<n)add('mid2',[i,i+2])}if(n>1)add('first',[0,1]);if(n>5)for(let i=1;i<n-3;i++)add('two',[i,i+1],[n-1,n]);
  const old=recent[key]||(recent[key]=[]),P=O.filter(o=>!old.includes(o[0])),kinds=[...new Set((P.length?P:O).map(o=>o[1]))].filter((k,_,a)=>a.length<2||k!==last.plan);if(!O.length||O.length===1&&old.length&&old[0]===O[0][0]){old.length=0;return null}
  const k=kinds[Math.random()*kinds.length|0],L_=(P.length?P:O).filter(o=>o[1]===k),o=L_[Math.random()*L_.length|0];last.plan=k;old.push(o[0]);while(old.length>Math.min(2,Math.max(1,O.length-1)))old.shift();return o[2]}
 let sayN=0;
 function say_(key,gain,rate,at=0,force){
  const miss=[key,A.words[key+'d']?key+'d':key].filter(k=>!A.buf[k]&&raw[k]);if(miss.length){const n=++sayN,d=dur(key)/rate;A.cur=null;A.key=key;A.kg=gain;A.curEnd=now()+at+d+.1;Promise.all(miss.map(need)).then(()=>{if(n===sayN&&A.buf[key])say_(key,gain,rate,at,force)});return at+d}
  used(key);used(key+'d');sayN++;const t0=now()+at,v=G(1),n=G(1,v),s=c.createBufferSource(),d=A.buf[key].duration/rate;v.gain.value=gain*.8;v.connect(A.mouth);s.buffer=A.buf[key];s.playbackRate.value=rate;s.connect(n);s.start(t0);const all=[v,n];let z=null;A.deep=null;
  const w=A.words[key+'d'];if(w&&A.buf[key+'d']&&(force||Math.random()<(HOT.test(key)?.65:.34)/(have(key+'w')?.72:1))){const p=plan(key,w);if(p){const m=G(0,v),F=.009;z=c.createBufferSource();z.buffer=A.buf[key+'d'];z.playbackRate.value=rate;z.connect(m);z.start(t0);all.push(m);A.deep=p;
    for(const[a,b]of p){const x=t0+Math.max(.012,a/rate),y=t0+b/rate;if(a<0){n.gain.setValueAtTime(0,t0);m.gain.setValueAtTime(1.12,t0)}else{n.gain.setValueAtTime(1,x-F);n.gain.linearRampToValueAtTime(0,x+F);m.gain.setValueAtTime(0,x-F);m.gain.linearRampToValueAtTime(1.12,x+F);
      if(Math.random()<.7)play(any('sw',6),{g:rnd(.25,.5)*gain*.8,rate:rnd(.8,1.1),at:Math.max(0,at+a/rate-.07),to:A.mouth,rv:0})}
     if(b<90){n.gain.setValueAtTime(0,y-F);n.gain.linearRampToValueAtTime(1,y+F);m.gain.setValueAtTime(1.12,y-F);m.gain.linearRampToValueAtTime(0,y+F)}}}}
  s.onended=()=>all.forEach(q=>q.disconnect());A.cur=s;A.cur2=z;A.curG=v;A.key=key;A.kg=gain;A.curEnd=t0+d;if(now()>quiet)duck(.5,Math.max(.1,d-.35));return at+d}
 function mouth(key,gain=1.25,rate,force){if(!c||!have(key))return 0;const w=!force&&have(key+'w')&&last.take!==key+'w'&&Math.random()<(A.hid&&A.dist<8?.6:.3)?key+'w':key;last.take=w;hush(.03);return say_(w,gain,rate||rnd(.97,1.03),0,force)}
 // laughs: a shuffled bag per mood, never the same clip twice running
 const MOOD={chase:['laugh',11,'mad',4,'wheeze',5,'fall',4],near:['low',5,'wheeze',5,'hush',3,'low',5,'fall',2],far:['laugh',11,'low',5,'wheeze',5,'fall',4]};
 function cackle(gain=1.1){if(!c)return 0;const m=her.state==='chase'||her.state==='caught'?'chase':A.dist<9?'near':'far';let b=bags[m];if(!b||!b.length){b=bags[m]=[];for(let i=0;i<MOOD[m].length;i+=2)for(let j=0;j<MOOD[m][i+1];j++)b.push(MOOD[m][i]+j);b.sort(()=>Math.random()-.5)}
  let k=b.pop();if(k===last.laugh&&b.length)k=b.pop();if(!have(k))return 0;last.laugh=k;
  if(busy()&&/^caught/.test(A.key)){play(k,{g:.32,rate:rnd(.88,.96),rv:.35});return dur(k)}// under her last words, not over them
  hush(.03);return say_(k,gain,rnd(.94,1.05))}
 // for the landing page: the picture tears. s = 0..1, stronger = longer and louder. Never starts or wakes the audio
 function glitch(s=.6){if(!c||A.muted||(c.state!=='running'&&!opt.ctx))return 0;s=clamp(num(s,.6));const b=clamp(Math.round(s*5.4),0,5);let i;do i=b+(Math.random()*3|0);while(i===last.gl);last.gl=i;const k='glitch'+i;if(!have(k))return 0;const rate=rnd(.92,1.08);sink(s,Math.min(1.2,dur(k)/rate));play(k,{g:.062+.098*s,rate,pan:rnd(-.3,.3),rv:.1,lp:2800,soft:.02});return dur(k)/rate}
 const her1=(k,g)=>{if(have(k)&&!busy())say_(k,g,rnd(.96,1.04))};
 function busy(){return!!c&&now()<A.curEnd}
 // she keeps still for s seconds: no humming, breathing or whispering of her own accord
 function still(s){humT=Math.max(humT,s);wetT=Math.max(wetT,s);earT=Math.max(earT,s)}
 function hush(t=.06){sayN++;if(c&&A.cur&&busy()){A.curG.gain.setTargetAtTime(0,now(),t/3);cut(A.cur,t);cut(A.cur2,t);duck(1,.01,.2)}A.cur=null;A.curEnd=0}
 // metres the sound travels > loudness. Heels: sharp beside you, plain in the same room, soft but clear through the wall of the next room, faint two rooms off, then gone. Her voice carries further
 const HEEL=[[1.5,1],[3,.46],[5,.23],[8,.11],[11,.07],[15,.043],[20,.022],[26,.009],[34,.002],[40,0]],VOICE=[[2,1],[4,.62],[7,.36],[11,.19],[16,.09],[22,.035],[28,0]];
 const curve=(t,d)=>{if(d<=t[0][0])return t[0][1];for(let i=1;i<t.length;i++)if(d<=t[i][0]){const[a,u]=t[i-1],[b,v]=t[i];return u+(v-u)*(d-a)/(b-a)}return 0};
 function listener(p,h){if(!c||!p)return;Object.assign(L,{x:num(p.x,L.x),y:num(p.y,1.6),z:num(p.z,L.z)});const l=c.listener,fx=num(p.fx,0),fy=clamp(num(p.fy,0),-.98,.98),fz=num(p.fz,-1);
  if(l.positionX){const t=now();for(const[k,v]of[['positionX',L.x],['positionY',L.y],['positionZ',L.z],['forwardX',fx],['forwardY',fy],['forwardZ',fz],['upX',0],['upY',1],['upZ',0]])l[k].setValueAtTime(v,t)}else{l.setPosition(L.x,L.y,L.z);l.setOrientation(fx,fy,fz,0,1,0)}
  if(h){her.x=num(h.x,her.x);her.z=num(h.z,her.z);her.state=h.state||her.state;her.wall=!!h.wall;const D=her.D=num(h.D,Math.hypot(her.x-L.x,her.z-L.z)),run=her.state==='chase'?.8:1,px=num(h.px,her.x),pz=num(h.pz,her.z),far=clamp((D-3)/12),w=her.wall;setPos(A.pan,px,.1,pz);setPos(A.vpan,px,1.7,pz);
   // walls dull it, distance takes the edge off, and the further she is the more of what you hear is echo
   const q=v=>+v.toPrecision(2);ease(A.stepF.frequency,q(w?1700-900*far:12000-8500*far),.15);ease(A.voiceF.frequency,q(w?1300-600*far:16000-10000*far),.15);
   ease(A.voiceG.gain,q(Math.max(h.call?.16:0,curve(VOICE,D)*(w?.75:1))),.12);ease(A.stepG.gain,q(curve(HEEL,D*run)),.12);ease(A.rvS.gain,q(.16+.6*far),.2);ease(A.rvV.gain,q(.12+.4*far),.2)}}
 // far-off life of the building: placed around you, never while she is chasing
 const SHOTS=[['pipe',3,.5,3],['drip',3,.4,6],['fardoor',2,.8,2],['groan',2,.5,2],['trolley',1,.35,1]];
 function shot(){if(boxT<=0&&Math.random()<.35){boxT=rnd(150,260);const a=rnd(0,6.28);play('musicbox',{g:.42,pos:{x:L.x+Math.cos(a)*9,z:L.z+Math.sin(a)*9},ref:5,roll:.8,rv:.3});return'musicbox'}
  let r=Math.random()*14;const s=SHOTS.find(q=>(r-=q[3])<0)||SHOTS[1];if(s[0]===last.shot&&s[0]!=='drip')return shot2();last.shot=s[0];const a=rnd(0,6.28),d=s[0]==='drip'?rnd(4,8):rnd(8,15);play(s[1]>1?any(s[0],s[1]):s[0],{g:s[2]*rnd(.75,1.15),rate:rnd(.92,1.08),pos:{x:L.x+Math.cos(a)*d,z:L.z+Math.sin(a)*d},y:2,ref:5,roll:.8,rv:.25});return s[0]}
 function shot2(){last.shot='';return shot()}
 function update(dt,s={}){
  if(!c)return;const was=mode;mode=s.mode||mode;const st=s.state||her.state,playing=mode==='play',ch=playing&&st==='chase',hid=!!s.hidden,dist=num(s.dist,99),t=now();A.dist=dist;A.hid=hid;if(A.ended&&(playing||mode==='menu'||mode==='won')){A.ended=false;hush();const e=A.end.gain;e.cancelScheduledValues(t);e.setTargetAtTime(1,t,.03);quiet=0;hb.v=0}her.state=st;
  title(mode==='menu');
  loopTo('chase',ch&&t>=quiet?.62:0,CHASE,.15,.7);
  if(s.room&&s.room!==room){room=s.room;const co=/corridor|hall/i.test(room);ease(A.ward.gain,co?0:.8,.25);ease(A.corr.gain,co?.75:0,.25)}else if(!room){room='-';ease(A.ward.gain,.8,.1)}
  // your breath: only when truly winded, or held small in a hiding place with her near
  const tired=1-clamp(num(s.stam,1)),b=!playing?0:hid?(dist<7?.16+tired*.2:tired>.6?.25:0):tired>.6?.25+(tired-.6)*1.6:0;loopTo('breath',Math.round(b*30)/30,0,.5,.6);if(A.loop.breath)ease(A.loop.breath.playbackRate,hid?.8:1,.6);
  // the heart fades over a few beats if the game stops asking for it
  if(playing&&hb.v>.02&&hb.n<5&&t-hb.t>hb.gap*1.25*(hb.n+1)){hb.n++;hb.v*=.6;beat(hb.v,hb.gap)}
  if(mode==='menu'){if(was!=='menu')menuT=2;menuT-=dt;if(menuT<=0){menuT=rnd(14,26);const r=Math.random();if(ti.want){menuT+=12;if(r<.5)play(any('low',5),{g:.22,rv:.5});else play(any('fardoor',2),{g:.4,pos:{x:L.x+6,z:L.z-6},ref:5,rv:.3})}else if(r<.4)play('musicbox',{g:.3,rv:.3});else if(r<.7)play(any('hum',4),{g:.4,rv:.5});else if(r<.85)play(any('low',5),{g:.3,rv:.5});else shot()}return}
  if(!playing||t<quiet)return;
  if(ch){shotT=Math.max(shotT,12);return}
  boxT-=dt;shotT-=dt;humT-=dt;wetT-=dt;earT-=dt;const calm=st==='patrol'||st==='search'||st==='investigate';
  if(shotT<=0){shotT=rnd(18,55);if(!busy())shot()}
  if(humT<=0&&!busy()){humT=rnd(45,100);if(st==='patrol'&&dist<22)her1(any('hum',4),1.1);else humT=8}
  if(earT<=0&&!busy()){if(calm&&dist<6&&(hid||Math.random()<.4)){earT=rnd(40,90);const p=Math.random()<.5?-.9:.9;play(Math.random()<.3?any('eard',4):any('ear',9),{g:.42,rate:rnd(.94,1.03),pan:p,rv:0,to:A.voice})}else earT=5}
  if(wetT<=0&&dist<7&&!busy()){wetT=rnd(5,11);her1(any('wet',6),1)}}
 return{A,ti,init,glitch,still,setMuted,listener,sfx,mouth,cackle,busy,hush,update,shot,play}}
