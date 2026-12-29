// throws the salts from several distances and directions, and films the longest throw
await speedBoot();window.parkOff=true;clearInterval(window.park);{const N=__nr,P=N.P,M=N.M,w=t=>new Promise(r=>setTimeout(r,t)),out=[],src=N.V.ren.domElement;
for(const[name,d,yaw]of[['1.5 m',1.5,-1.57],['1.5 m, back turned',1.5,1.57],['4 m',4,-1.57],['6.5 m',6.5,-1.57],['6.5 m, back turned',6.5,1.57],['8 m',8,-1.57]]){N.startGame(null);await w(50);if(N.mode!=='play')document.querySelector('#ovGo').click();await w(100);N.st.salts=1;P.x=17;P.z=17;P.yaw=yaw;P.pitch=-.05;Object.assign(M,{x:17+d,z:17,state:'chase',path:[],grace:0,hit:0,sus:1,face:-1.57,blind:0});const ready=N.saltReady();
 const film=name==='6.5 m';let g,c;if(film){c=document.createElement('canvas');c.width=1640;c.height=620;g=c.getContext('2d')}const t0=performance.now();N.useSalts();let hit=0;
 if(film){for(let i=0;i<8;i++){while(performance.now()-t0<200+i*75)await new Promise(requestAnimationFrame);N.V.render();g.drawImage(src,(i%4)*410,(i/4|0)*310,406,306);if(!hit&&M.state==='stun')hit=performance.now()-t0}window.shots={toss:c.toDataURL('image/jpeg',.9)}}
 else for(let i=0;i<60&&!hit;i++){await w(16);if(M.state==='stun')hit=performance.now()-t0}
 out.push([name,ready?'ready':'no','hit '+Math.round(hit)+' ms','salts left '+N.st.salts,N.mode].join(' · '))}
window.to=out}
window.OUTL?JSON.stringify(['toss']):JSON.stringify(to)
