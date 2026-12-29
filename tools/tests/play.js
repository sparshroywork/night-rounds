// a scripted quarter of a minute of play: walk the wards, open drawers, bring the power back, be chased and caught. Reports every slow frame with what was happening
await speedBoot();{const N=__nr,P=N.P,M=N.M,w=t=>new Promise(r=>setTimeout(r,t));if(window.keepAuto)N.V.lockQ=false;N.S.setMuted(false);
const parts={};const time=(o,k,n)=>{const f=o[k];if(!f)return;o[k]=function(...a){const t=performance.now(),r=f.apply(this,a);const q=parts[n]||(parts[n]=[0,0,0]),d=performance.now()-t;q[0]+=d;q[1]++;q[2]=Math.max(q[2],d);return r}};
time(N.V,'render','draw');time(N.agnes,'update','agnes');time(N.S,'update','sound');time(N.S,'listener','listener');time(N.V,'tick','lamps');
const rs=[];const raf=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>raf(t=>{const a=performance.now();f(t);rs.push(performance.now()-a)});
window.jtag='walk';const J=jank(window.JMS||34);const t0=performance.now();
const key=(k,d)=>dispatchEvent(new KeyboardEvent(d?'keydown':'keyup',{key:k,code:'Key'+k.toUpperCase(),bubbles:true}));
const leg=async(x0,z0,x1,z1,ms,tag)=>{window.jtag=tag;const n=ms/16,y=Math.atan2(-(x1-x0),-(z1-z0));for(let t=performance.now(),e=t+ms;t<e;t=performance.now()){const k=1-(e-t)/ms;P.x=x0+(x1-x0)*k;P.z=z0+(z1-z0)*k;P.yaw=y+Math.sin(k*9)*.5;await new Promise(r=>raf(r))}};
const open=[];for(let x=3;x<66;x+=2)if(!N.solid(N.cellOf(x),N.cellOf(17)))open.push(x);
await leg(open[0],17,open[open.length-1],17,3500,'corridor');await leg(29,3,29,30,1800,'cross');await leg(13,5,20,17,1200,'ward');
jtag='drawer';for(const i of[0,3,6]){const d=N.drawers[i];if(!d)continue;P.x=d.fx;P.z=d.fz;await w(150);try{N.search(i)}catch(e){}await w(450)}
jtag='power';P.x=21;P.z=17;P.yaw=1.5;N.G.power=true;N.st.power=true;N.applyPower(true);await w(1800);
jtag='chase';window.parkOff=true;Object.assign(M,{x:31,z:17,grace:0,state:'chase',path:[],sus:1.2,lost:0});P.yaw=-1.57;await w(2200);
jtag='caught';N.caught(false);await w(2800);
const j=J(),by={};for(const[ms,t]of j.long)(by[t]||(by[t]=[])).push(ms);rs.sort((a,b)=>a-b);
window.playOut=JSON.stringify({s:((performance.now()-t0)/1e3).toFixed(1),frames:j.frames,fps:+(j.frames/((performance.now()-t0)/1e3)).toFixed(1),slowFrames:j.long.length,by,script:{mid:+rs[rs.length>>1].toFixed(1),p95:+rs[Math.floor(rs.length*.95)].toFixed(1),max:+rs[rs.length-1].toFixed(1)},parts:Object.fromEntries(Object.entries(parts).map(([k,q])=>[k,[+(q[0]/q[1]).toFixed(2),+q[2].toFixed(1)]])),lv:N.V.lv,ps:N.V.ps,w:N.V.ren.domElement.width})}
playOut
