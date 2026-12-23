// random inputs plus an oracle: phase must keep moving, she must stay out of walls and closed doors
import{R,start,step,key,mouse,DT}from'./sim.mjs';const{G,P,N,L}=R;const n=+process.argv[2]||40,off=+process.argv[3]||0,bad=[];let tot=0,maxgap=0,minNext=1e9;const stc={};
const door={office:[15.6,-.05,16.6,.25],store:[4.4,2.95,5.4,3.25]};const inb=(x,z,b)=>x>b[0]&&x<b[2]&&z>b[1]&&z<b[3];
for(let s=1+off;s<=n+off;s++){start(s*7919);const down={};let lastR=0,lastT=0,rep={},act=0,ln=[N.x,N.z],still=0;const hold=(c,v)=>{if(!!down[c]!==v){down[c]=v;key(c,v)}};
 for(let i=0;i<30*600&&true;i++){if(R.mode!=='play')break;
  if((act-=DT)<0){act=.2+Math.random()*2;hold('KeyW',Math.random()<.6);hold('KeyA',Math.random()<.15);hold('KeyE',Math.random()<.4);hold('ShiftLeft',Math.random()<.08);hold('Space',Math.random()<.3);const q=Math.random();if(q<.08)key('KeyC',1);else if(q<.14)key('KeyL',1);else if(q<.3&&(G.box||Math.random()<.1)){G.box=1;key('KeyM',1)}else if(q<.34)R.enterBed&&!P.bed&&!G.paper&&N.st!=='caught'&&R.enterBed(L.beds.filter(b=>!b.used)[Math.random()*L.beds.filter(b=>!b.used).length|0]);if(G.paper&&Math.random()<.7)key('KeyE',1)}
  mouse((Math.random()-.5)*60,(Math.random()-.5)*20+P.pitch*20);const px=N.x,pz=N.z,ps=N.st;G.caught=Math.min(G.caught,1)*(N.st==='caught'?0:1);step();tot+=DT;stc[N.st]=(stc[N.st]||0)+DT;
  const once=(k,...a)=>{if(!rep[k]){rep[k]=1;bad.push([s,G.t.toFixed(1),k,...a].join(' '))}};
  if(!Number.isFinite(N.x+N.z+P.x+P.z+N.wake+N.yaw))once('NAN');
  for(const w of [...L.walls,...L.cols])if(inb(N.x,N.z,w)&&N.st!=='caught')once('NURSE IN '+(w[5]||'wall'+w),N.x.toFixed(2),N.z.toFixed(2),N.st);
  for(const k in door)if(!G.open[k]&&inb(N.x,N.z,door[k])&&N.st!=='caught')once('NURSE IN DOOR '+k);
  if(ps!=='caught'&&N.st!=='caught'&&Math.hypot(N.x-px,N.z-pz)>.15)once('JUMP',ps,N.st);
  if(P.x>19||P.x<-1||P.z<-8||P.z>7||(!G.open.office&&P.x>13.2&&P.z<-.1)||(!G.open.store&&P.z>3.1))once('PLAYER OUT',P.x.toFixed(2),P.z.toFixed(2));
  if(G.round!==lastR){lastR=G.round;const g=G.t-lastT;maxgap=Math.max(maxgap,g);lastT=G.t}if(G.t-lastT>260)once('NO ROUND FOR 260s',G.phase,N.st,'bell',G.bell.toFixed(0),'bt',G.bt);
  if(L.beds.every(b=>b.used))once('NO FREE BED');if(!P.bed&&G.phase==='free'&&(G.round>=1&&!G.open.office||G.round>=2&&!G.open.store))rep.owe=(rep.owe||0)+DT;else rep.owe=0;if(rep.owe>90)once('DOOR OWED 90s',N.st,N.wake|0);
  if(Math.hypot(N.x-ln[0],N.z-ln[1])>.05||!['patrol','round','unlock','look'].includes(N.st)){ln=[N.x,N.z];still=0}else if((still+=DT)>8)once('NURSE STILL 8s',N.st,N.x,N.z);
 }for(const c in down)key(c,false)}
console.log(`${n} fuzz nights, ${(tot/60).toFixed(0)} game minutes, longest gap between rounds ${maxgap.toFixed(0)} s, states`,Object.fromEntries(Object.entries(stc).map(([k,v])=>[k,Math.round(v)])));console.log(bad.slice(0,40).join('\n')||'no violations')
