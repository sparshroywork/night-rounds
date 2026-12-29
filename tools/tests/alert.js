// sprinting within a room and a half alerts her and she says so once; walking, or sprinting further off, does not
await speedBoot();window.parkOff=true;clearInterval(window.park);{const N=__nr,P=N.P,M=N.M,w=t=>new Promise(r=>setTimeout(r,t)),out=[];const key=(k,c,d)=>dispatchEvent(new KeyboardEvent(d?'keydown':'keyup',{key:k,code:c,bubbles:true}));
const said=[];const m=N.S.mouth;N.S.mouth=(k,...a)=>{said.push(k);return m(k,...a)};
for(const[name,run,x,z]of[['run 17 m, walls',1,24,27.5],['run 23 m',1,37,27],['walk 8 m, walls',0,12,27]]){N.startGame(null);await w(50);if(N.mode!=='play')document.querySelector('#ovGo').click();await w(100);P.x=9;P.z=17;P.yaw=-1.57;P.stam=1;Object.assign(M,{x,z,state:'patrol',path:[],grace:0,sus:0,blind:99,face:0});const d0=Math.hypot(M.x-P.x,M.z-P.z);said.length=0;if(run)key('Shift','ShiftLeft',1);key('w','KeyW',1);
 const seen=new Set();for(let i=0;i<30;i++){await w(50);if(!run||i<4){}seen.add(M.state);M.sus=0}const sub=document.querySelector('#sub').textContent;key('w','KeyW',0);key('Shift','ShiftLeft',0);out.push([name,'start '+d0.toFixed(1),'end '+Math.hypot(M.x-P.x,M.z-P.z).toFixed(1),[...seen].join('>'),said.join(),seen.has('investigate')?sub:''])}
window.al=JSON.stringify(out)}
al
