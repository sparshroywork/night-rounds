// Runs the game in a separate hidden Chrome that has no graphics card (everything is drawn by the processor), or with a slowed-down processor.
// node tools/tests/weak.mjs <soft|slow> <desk|phone> [page] [js file to run after boot]
import{spawn}from'child_process';import{mkdtempSync,readFileSync,writeFileSync,rmSync}from'fs';import{tmpdir}from'os';import{join}from'path';
const[mode='soft',size='desk',page='upgrade.html',script,shot]=process.argv.slice(2),dir=mkdtempSync(join(tmpdir(),'nrweak-')),port=9300+Math.floor(Math.random()*600);
const ph=size==='phone',W=ph?760:1280,H=ph?360:720;
const ch=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--remote-debugging-port='+port,'--user-data-dir='+dir,'--no-first-run','--mute-audio','--disable-extensions','--autoplay-policy=no-user-gesture-required',`--window-size=${W},${H}`,...(mode==='soft'?['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']:['--use-angle=metal']),'about:blank'],{stdio:'ignore'});
process.on('exit',()=>ch.kill('SIGKILL'));
const end=c=>{ch.kill();setTimeout(()=>{try{rmSync(dir,{recursive:true,force:true})}catch(e){}process.exit(c)},700)};
setTimeout(()=>{console.log('TIMEOUT');end(1)},+(process.env.LIMIT||110)*1000);
const w=t=>new Promise(r=>setTimeout(r,t));let tabs;for(let i=0;i<60;i++){try{tabs=await(await fetch(`http://127.0.0.1:${port}/json`)).json();if(tabs.find(t=>t.type==='page'))break}catch(e){}await w(200)}
const ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0;const wait=new Map(),errs=[];
ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id){wait.get(d.id)?.(d);wait.delete(d.id)}else if(d.method==='Runtime.exceptionThrown')errs.push(d.params.exceptionDetails.exception?.description?.slice(0,300)||d.params.exceptionDetails.text);else if(d.method==='Runtime.consoleAPICalled'&&/error|warning/.test(d.params.type))errs.push(d.params.args.map(a=>a.value||a.description).join(' ').slice(0,300))};
const send=(method,params={})=>new Promise(r=>{wait.set(++id,r);ws.send(JSON.stringify({id,method,params}))});
const js=async x=>{const r=await send('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true,userGesture:true,replMode:true});return r.result?.exceptionDetails?'ERR '+(r.result.exceptionDetails.exception?.description||r.result.exceptionDetails.text):r.result?.result?.value};
await send('Runtime.enable');await send('Page.enable');await send('Emulation.setDeviceMetricsOverride',{width:W,height:H,deviceScaleFactor:ph?2.6:1,mobile:ph});if(ph)await send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:5});
if(mode==='slow')await send('Emulation.setCPUThrottlingRate',{rate:+(process.env.RATE||6)});
await send('Page.navigate',{url:(process.env.BASE||'http://localhost:8080/')+page+(page.includes('?')?'&':'?')+'w='+Date.now()});await w(300);
const t0=Date.now();console.log('open ms',await js(`await (async()=>{for(let i=0;i<1600&&(!window.__nr||document.documentElement.classList.contains('nrl'));i++)await new Promise(r=>setTimeout(r,50));return Math.round(performance.now())})()`));
await js(readFileSync(new URL('./speed.js',import.meta.url),'utf8'));
const out=await js(script?readFileSync(script,'utf8'):`await speedBoot();const v=speedViews().filter((_,i)=>i%5==0);JSON.stringify([__nr.V.q,__nr.V.ren.domElement.width,await speedRun(1,v)])`);if(process.env.OUT&&!/^ERR/.test(out)){for(const k of JSON.parse(out))writeFileSync(process.env.OUT+k+'.jpg',Buffer.from((await js(`shots[${JSON.stringify(k)}]`)).split(',')[1],'base64'))}else console.log(out);
if(shot){const s=await send('Page.captureScreenshot',{format:'jpeg',quality:85});writeFileSync(shot,Buffer.from(s.result.data,'base64'))}
if(errs.length)console.log('ERRORS',[...new Set(errs)].slice(0,8));end(0);
