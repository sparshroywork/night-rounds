import{R,key,mouse,DT,start,step}from'./sim.mjs';
const{G,P,N,L}=R;const ang=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a)),hyp=Math.hypot;
// opt: ignore (never uses a bed), wrong (always wrong posture), nobreath, sprint, box (uses music box), dwell (seconds of looking about after each act)
export function run(sd,opt={}){start(sd);const dw=opt.dwell??1.5;const known={},down={},log=[];let pt=0,wait=opt.first??6,pa=null,rt=0,goal='',stuck=0,lx=0,lz=0,stT=0,lastSt='',lastBed=null,tdone=0,bx=0,maxT=opt.max||1200,cap=0,hid=0,rounds=0;
 const hold=(c,v)=>{if(!!down[c]!==!!v){down[c]=!!v;key(c,!!v)}},tap=c=>{key(c,true);key(c,false)};
 const res={seed:sd,stuck:[],caught:0,ev:[]};const ev=(...a)=>res.ev.push([+G.t.toFixed(1),...a]);
 const aim=(x,y,z)=>{const ey=P.crouch?.95:1.62,ty=Math.atan2(-(x-P.x),-(z-P.z)),tp=Math.atan2(y-ey,hyp(x-P.x,z-P.z)),dy=ang(P.yaw,ty),dp=tp-P.pitch,m=5*DT;mouse(-Math.max(-m,Math.min(m,dy))/.0021,-Math.max(-m,Math.min(m,dp))/.0021);return Math.abs(dy)<.12&&Math.abs(dp)<.12};
 let route=null,ri=0,rk='',rtm=0;
 const walk=(x,z,o={})=>{const k=x.toFixed(1)+','+z.toFixed(1);if(rk!==k||(rtm-=DT)<0){route=R.path(P.x,P.z,x,z);ri=1;rk=k;rtm=1.5}if(!route)return false;let w=route[ri]||route[route.length-1];while(ri<route.length-1&&hyp(w.x-P.x,w.z-P.z)<.2)w=route[++ri];
  const d=hyp(w.x-P.x,w.z-P.z);if(ri>=route.length-1&&d<.15){hold('KeyW',0);return true}const ok=aim(w.x,1.3,w.z),da=Math.abs(ang(P.yaw,Math.atan2(-(w.x-P.x),-(w.z-P.z))));hold('KeyW',da<.6);hold('ShiftLeft',o.run);return false};
 const stop=()=>{hold('KeyW',0);hold('ShiftLeft',0);hold('KeyS',0)};
 // walk up to an interactable and hold E on it
 const use=(m,sx,sz,o)=>{const it=R.interact().find(m);if(it&&hyp(it.x-P.x,it.z-P.z)<(it.r||1.6)-.15){stop();const a=aim(it.x,it.y,it.z);const t=P.ht;if(a&&t&&t.l===it.l)hold('KeyE',1);else hold('KeyE',0);return true}hold('KeyE',0);if(walk(sx,sz,o)&&it){aim(it.x,it.y,it.z)}return false};
 const beds=()=>L.beds.filter(b=>!b.used&&!b.dead);const near=(a,f)=>[...a].sort((p,q)=>f(p)-f(q))[0];const dP=(x,z)=>hyp(x-P.x,z-P.z);
 const bedAt=b=>[b.x+.8*b.d,b.z+.3*b.d];
 while(R.mode==='play'&&G.t<maxT){
  const pd=hyp(N.x-P.x,N.z-P.z),hunt=N.st==='hunt'||N.st==='rise';if(N.st!==lastSt){if(opt.trace)ev('N',lastSt+'>'+N.st,'wake',N.wake|0,'ph',G.phase,'pd',pd.toFixed(1));lastSt=N.st;stT=0}stT+=DT;if(G.caught>cap){cap=G.caught;ev('CAUGHT',cap,'bed',P.bed&&P.bed.id)}
  if(opt.hunt&&!res.inj&&G.t>opt.hunt&&!P.bed&&!G.paper){const c=[[15,1.6],[10,1.6],[6.6,1.6],[2,1.6],[6.6,-3.9],[3.4,-4],[9.6,-4],[12,-4]].filter(q=>{const d=dP(...q);return d>2.5&&d<9});if(c.length){const q=c[Math.random()*c.length|0];N.x=q[0];N.z=q[1];N.path=null;R.wake(100);res.inj=dP(...q)}}
  if(res.inj&&(G.caught||N.st==='look')){res.out=G.caught?'caught':P.bed?'bed':'outran';break}
  if(P.bed!==lastBed){lastBed=P.bed;rt=0;if(P.bed)ev('in',P.bed.id)}
  // stuck: wants to walk but does not move for 4 s
  if(down.KeyW&&!P.bed&&!G.paper&&N.st!=='caught'){if(dP(lx,lz)<.25){stuck+=DT;if(stuck>4){res.stuck.push([+G.t.toFixed(1),P.x.toFixed(2),P.z.toFixed(2),goal]);stuck=0}}else{stuck=0;lx=P.x;lz=P.z}}else{stuck=0;lx=P.x;lz=P.z}
  if(N.st==='caught'){stop();hold('KeyE',0);hold('Space',0);step();continue}
  if(G.paper){stop();hold('KeyE',0);pt+=DT;if(pt>(opt.read??3.5)){pt=0;tap('KeyE');wait=.3}step();continue}pt=0;
  if(P.bed){const b=P.bed;stop();hold('KeyE',0);rt+=DT;const k=known[b.id],want=k?(opt.wrong?({back:'left',left:'right',right:'left'})[k.w]:k.w):P.post,mine=N.st==='check'&&N.bed===b;
   if(rt>.8&&!(mine&&N.chk>=1)&&k){if(P.post!==want){const o=['right','back','left'];tap(o.indexOf(want)>o.indexOf(P.post)?'KeyA':'KeyD');rt=.3}else if(b.lamp!==(opt.wrong?!k.l:k.l)){tap('KeyL');rt=.3}}
   const lean=mine&&(N.chk===1||N.chk===2);cap=G.caught;res.lean=lean?(res.lean||0)+DT:0;hold('Space',!opt.nobreath&&lean&&res.lean>(opt.react??.7));
   const away=G.phase==='free'&&!hunt&&N.wake<(opt.up||60)&&(pd>2.2)&&N.st!=='look'||opt.leaveAt&&opt.leaveAt(G.t);hid=away?hid+DT:0;if(hid>1.2)hold('KeyE',1);step();continue}
  hold('Space',0);
  if(wait>0&&!hunt){wait-=DT;stop();hold('KeyE',0);step();continue}
  const papers=G.got[0]&&G.got[1]&&G.got[2],free=beds(),kn=free.filter(b=>known[b.id]);
  if(hunt&&!opt.ignore){goal='flee';if(opt.hd&&Math.random()<.15)ev('f',P.x.toFixed(1),P.z.toFixed(1),'n',N.x.toFixed(1),N.z.toFixed(1),'k',down.KeyW,down.KeyE,P.ht&&P.ht.l,P.run,P.crouch,wait.toFixed(1));// run to the bed that is furthest from her unless she can see, then get in
   if(P.crouch)tap('KeyC');const vis=R.los();const b=near(free,q=>dP(q.x,q.z)-(opt.near?.3:.8)*hyp(q.x-N.x,q.z-N.z));use(o=>o.l==='Get into bed '+b.id,...bedAt(b),{run:1});if(vis&&pd<9)hold('KeyE',0),opt.dumb||(dP(...bedAt(b))<1&&walk(near([[15,1.6],[2,1.6],[1,-4],[12,-5]],q=>-hyp(q[0]-N.x,q[1]-N.z)+.5*dP(...q))[0],1.6,{run:1}));step();continue}
  if(G.phase!=='free'&&!opt.ignore&&!papers){goal='bed';const b=near(kn.length?kn:free,q=>dP(q.x,q.z));if(P.crouch)tap('KeyC');if(!known[b.id]&&(G.phase==='bell'&&G.bt>6))use(o=>o.l==='Read chart, bed '+b.id,...b.foot);else use(o=>o.l==='Get into bed '+b.id,...bedAt(b),{run:opt.sprint});;if(opt.dbg)ev('b',b.id,P.x.toFixed(2),P.z.toFixed(2),P.ht&&P.ht.l,P.hk.toFixed(2),down.KeyE);if(G.paper)known[b.id]={w:b.want,l:b.wl};step();continue}
  if(opt.dbg)ev('dbg',goal,P.x.toFixed(2),P.z.toFixed(2),P.ht&&P.ht.l,P.hk.toFixed(2));
  // keep clear of her
  if(!opt.sprint&&!opt.bold){const cr=!opt.upright&&(pd<4||N.wake>=40&&pd<8);if(cr!==P.crouch&&(cr||pd>5))tap('KeyC');
   if(pd<1.9&&N.st!=='check'&&!papers){goal='avoid';const a=Math.atan2(P.x-N.x,P.z-N.z);let best=null,bs=-9;for(let i=0;i<12;i++){const c=i*Math.PI/6,x=P.x+Math.sin(c)*1.5,z=P.z+Math.cos(c)*1.5,r=R.path(P.x,P.z,x,z);if(!r)continue;const e=r[r.length-1];if(!R.clear(r[0],e))continue;const s=hyp(e.x-N.x,e.z-N.z)-.3*Math.abs(ang(a,c));if(s>bs){bs=s;best=e}}if(best){hold('KeyE',0);walk(best.x,best.z);step();continue}}}
  if(G.box&&(opt.box==='use'&&N.wake>30&&pd<9)){tap('KeyM');ev('box');bx++;step();continue}
  if(papers){goal='exit';use(o=>o.l==='Unbolt the exit',18.2,1.6,{run:opt.sprint});step();continue}
  const o=[];if(!G.got[0])o.push(...G.spots.filter(s=>s.id.startsWith('ns')));if(!G.got[1]&&G.open.office)o.push(...G.spots.filter(s=>/^(d1|d3|co|sc)$/.test(s.id)));if(!G.got[2]&&G.open.store)o.push(...G.spots.filter(s=>/^(cs|r1|r2|bx)$/.test(s.id)));const todo=o.filter(s=>!s.done);
  if(!kn.length&&free.length&&!opt.ignore){goal='chart';const b=near(free,q=>dP(...q.foot));use(q=>q.l==='Read chart, bed '+b.id,...b.foot,{run:opt.sprint});if(G.paper)known[b.id]={w:b.want,l:b.wl};step();for(const q of L.beds)if(!q.read)delete known[q.id];else known[q.id]={w:q.want,l:q.wl};continue}
  if(todo.length){const s=near(todo,q=>dP(q.x,q.z));goal=s.id;const c=G.spots.filter(q=>q.done).length;use(q=>q.s===s,s.x,s.z,{run:opt.sprint});step();if(G.spots.filter(q=>q.done).length>c){wait=dw;hold('KeyE',0)}continue}
  // nothing to do: wait by a known bed, or read more charts
  goal='wait';stop();hold('KeyE',0);const un=free.filter(b=>!b.read);if(un.length&&!opt.ignore&&kn.length<2){const b=near(un,q=>dP(...q.foot));use(q=>q.l==='Read chart, bed '+b.id,...b.foot);step();if(G.paper)known[b.id]={w:b.want,l:b.wl};continue}
  const b=kn[0]||L.beds[0];walk(b.foot[0],b.foot[1]);step()}
 for(const c in down)key(c,false);const win=/Discharged/.test(els.eh?.textContent)&&R.mode==='end';
 return Object.assign(res,{win,mode:R.mode,t:Math.round(G.t),caught:G.caught,perfect:G.perfect,rounds:G.round,peak:Math.round(G.peak),got:G.got.join(''),phase:G.phase,nst:N.st,open:JSON.stringify(G.open),bx})}
export const sum=(rs,n)=>{const w=rs.filter(r=>r.win).map(r=>r.t).sort((a,b)=>a-b);console.log(`${n}: ${w.length}/${rs.length} won, time min ${w[0]} med ${w[w.length>>1]} max ${w[w.length-1]}; caught0 ${rs.filter(r=>!r.caught).length} caught1 ${rs.filter(r=>r.caught===1).length} caught2 ${rs.filter(r=>r.caught===2).length}; stuck ${rs.filter(r=>r.stuck.length).length}; timeouts ${rs.filter(r=>r.mode==='play').length}; perfect ${rs.reduce((a,r)=>a+r.perfect,0)}/${rs.reduce((a,r)=>a+r.rounds,0)}; mean peak ${Math.round(rs.reduce((a,r)=>a+r.peak,0)/rs.length)}`)};
