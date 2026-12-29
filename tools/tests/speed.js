// paste-in helper for speed checks (localhost only): draws the same fixed views many times and times them on the graphics card and the processor
window.speedBoot=async()=>{const w=t=>new Promise(r=>setTimeout(r,t));Element.prototype.requestPointerLock=()=>Promise.resolve();
 for(let i=0;i<600&&(!window.__nr||document.documentElement.classList.contains('nrl'));i++)await w(50);
 document.querySelector('#play').click();await w(700);document.querySelector('#ovGo').click();await w(2500);
 for(let i=0;i<100&&!__nr.S.A.ready;i++)await w(50);__nr.V.lockQ=true;
 window.park=setInterval(()=>{if(window.parkOff)return;Object.assign(__nr.M,{x:65,z:3,grace:99,path:[],state:'patrol',sus:0})},30)};
window.speedViews=()=>{const S=2,v=[],N=__nr;for(let z=1;z<60&&v.length<200;z+=2)for(let x=1;x<76;x+=2)if(!N.solid(N.cellOf(x),N.cellOf(z))&&((x*7+z*13)%31<4))v.push([x,z,((x+z)%4)*Math.PI/2+.3]);return v};
window.speedRun=async(n=6,views)=>{const N=__nr,V=N.V,ren=V.ren,gl=ren.getContext(),px=new Uint8Array(4),cam=V.camera,vs=views||speedViews(),out=[];
 const sync=()=>{gl.bindFramebuffer(gl.FRAMEBUFFER,null);ren.state.reset?.();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px)};ren.info.autoReset=false;
 for(const[x,z,y]of vs){N.P.x=x;N.P.z=z;N.P.yaw=y;N.P.pitch=0;cam.position.set(x,1.62,z);cam.rotation.set(0,y,0);cam.updateMatrixWorld();for(let i=0;i<12;i++)V.aim(.05,16);V.render();sync();
  ren.info.reset();const t0=performance.now();for(let i=0;i<n;i++)V.render();const c=(performance.now()-t0)/n;sync();const g=(performance.now()-t0)/n;out.push([g,c,ren.info.render.calls/n,ren.info.render.triangles/n,x,z,y]);await new Promise(r=>setTimeout(r))}
 ren.info.autoReset=true;const q=(i,p)=>{const a=out.map(o=>o[i]).sort((a,b)=>a-b);return +a[Math.min(a.length-1,Math.floor(a.length*p))].toFixed(2)};
 return{views:out.length,frameMs:{mid:q(0,.5),p90:q(0,.9),max:q(0,1)},cpuMs:{mid:q(1,.5),p90:q(1,.9)},calls:{mid:q(2,.5),max:q(2,1)},ktris:{mid:Math.round(q(3,.5)/1e3),max:Math.round(q(3,1)/1e3)},worst:out.sort((a,b)=>b[0]-a[0]).slice(0,3).map(o=>o.map(k=>+k.toFixed(1)))}};
// frames of the running game that took too long, with what was going on
window.jank=(ms=20)=>{const L=[];let l=performance.now(),on=true;const f=t=>{const n=performance.now();if(n-l>ms)L.push([Math.round(n-l),window.jtag||'']);l=n;f.n++;on&&requestAnimationFrame(f)};f.n=0;requestAnimationFrame(f);return()=>{on=false;return{frames:f.n,long:L}}};
