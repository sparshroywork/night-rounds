// cuts every hand action short (caught, hiding, pausing, starting again, another action on top) and checks nothing is lost, left hanging or doubled
await speedBoot();window.parkOff=true;clearInterval(window.park);const N=__nr,M=N.M,P=N.P,w=t=>new Promise(r=>setTimeout(r,t)),out=[];
setInterval(()=>{if(!window.free)Object.assign(M,{x:65,z:3,grace:99,path:[],state:'patrol',sus:0})},16);
const begin=async()=>{N.startGame(null);await w(60);if(N.mode!=='play')document.querySelector('#ovGo').click();await w(120)};
const near=(x,z)=>{for(let d=.7;d<1.6;d+=.1)for(let a=0;a<6.28;a+=.3)if(!N.collide(x+Math.sin(a)*d,z+Math.cos(a)*d)){P.x=x+Math.sin(a)*d;P.z=z+Math.cos(a)*d;return}};
const F=()=>N.items.filter(i=>i.type==='fuse');
const act={take(){const i=F().find(i=>!i.taken);near(i.x,i.z);N.take(i)},fit(){N.st.fuses=1;N.fitFuses()},salt(){const i=N.st.stash.find(i=>!N.st.searched.includes(i));N.search(i)},junk(){const i=N.drawers.findIndex((d,i)=>!N.st.stash.includes(i)&&d.node&&!N.st.searched.includes(i));N.search(i)},toss(){N.st.salts=2;P.x=17;P.z=17;P.yaw=-1.57;window.free=1;Object.assign(M,{x:19.6,z:17,state:'chase',path:[],grace:0,hit:0});N.useSalts()},swipe(){N.st.key=true;N.exitTry()},gate(){N.st.fitted=3;N.G.power=N.st.power=true;N.applyPower(true);P.x=52.2;P.z=15.3;P.yaw=0;N.pushGate()}};
const cut={caught(){N.caught(false)},hide(){const h=N.hides.filter(h=>h.kind==='locker').sort((a,b)=>Math.hypot(b.px-65,b.pz-3)-Math.hypot(a.px-65,a.pz-3))[0];P.x=h.px;P.z=h.pz;N.hide(h)},pause(){dispatchEvent(new KeyboardEvent('keydown',{key:'p',code:'KeyP',bubbles:true}))},restart(){return begin()},over(){act.junk()}};
const bad=(...a)=>out.push(a.join(' '));let n=0;
for(const a in act)for(const c in cut){if(window.ACTS&&!ACTS.includes(a))continue;const t=[90,300,520][n++%3];await begin();const s0=N.st.salts;act[a]();const want=a==='toss'?1:s0;await w(t);await cut[c]();
 if(c==='pause'){await w(500);if(N.mode!=='paused')bad(a,c,'not paused');document.querySelector('#ovGo').click()}
 if(c==='hide'){await w(500);if(N.mode==='play'&&P.hidden){N.unhide()}}
 window.free=0;await w(c==='caught'?2300:2700);const st=N.st,H=N.hands,tag=a+'/'+c+'@'+t;
 if(c==='caught'){if(N.mode==='play')bad(tag,'still playing')}
 else{if(N.mode!=='play'&&a!=='swipe')bad(tag,'mode',N.mode);
  if(H.arms.R.act&&c!=='restart'&&H.arms.R.act.t>3)bad(tag,'hand stuck');
  const vis=Object.keys(H.IT).filter(k=>H.IT[k].o.visible),exp=['torch',...(st.fuses?['fuse']:[])];if(N.mode==='play'&&vis.sort().join()!==exp.sort().join())bad(tag,'in hands',vis,'expected',exp);
  if(c!=='restart'){if(a==='fit'&&(st.fuses||st.fitted!==1))bad(tag,'fuses',st.fuses,'fitted',st.fitted);if(a==='take'&&!st.fuses)bad(tag,'fuse lost');if(a==='swipe'&&!st.open)bad(tag,'exit shut');if(a==='gate'&&(!st.gate||N.solid(25,6)))bad(tag,'gate shut');if(a==='toss'&&(st.salts!==want||M.hit))bad(tag,'salts',st.salts,'hit',M.hit)}
  else if(st.fuses||st.fitted||st.open||st.gate||st.power||!N.solid(25,6))bad(tag,'left over',st.fuses,st.fitted,st.open);
  for(const i of N.items)if(i.taken===i.mesh.visible)bad(tag,i.type,'taken',i.taken,'seen',i.mesh.visible)}}
JSON.stringify({tried:n,problems:out})
