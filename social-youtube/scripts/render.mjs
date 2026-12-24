// Frames of film.html in the current folder through Chrome; called by cut.py.
// render.mjs s <t>... writes s_<t>.jpg | render.mjs v <from frame> <to frame> <out.mp4> at 30 fps
// film.html must define draw(seconds), which may return a promise.
import {spawn} from 'node:child_process';import fs from 'node:fs';
// Near-black turns green when rounded to 8 bits: convert in 10 bits with dither, and offset red and blue by a hair.
const VF='scale=in_range=full:in_color_matrix=bt601,format=gbrp10le,lutrgb=r=val+7:b=val+5,scale=out_range=tv:out_color_matrix=bt709:sws_dither=ed:flags=accurate_rnd+full_chroma_int,format=yuv420p';
const dir=process.cwd(),[mode,...a]=process.argv.slice(2);
const ch=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--use-angle=metal','--enable-gpu','--hide-scrollbars','--remote-debugging-port=0',`--user-data-dir=${dir}/prof${process.pid}`,'--no-first-run','--window-size=1920,1080','file://'+dir+'/film.html'],{stdio:['ignore','ignore','pipe']});
const port=await new Promise(r=>{let b='';ch.stderr.on('data',d=>{b+=d;const m=b.match(/ws:\/\/[^:]+:(\d+)/);if(m)r(m[1])})});
let pg;for(let i=0;i<80&&!pg;i++){pg=(await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(p=>p.type=='page'&&p.url.includes('film.html'));if(!pg)await new Promise(r=>setTimeout(r,150))}
const ws=new WebSocket(pg.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0,ff,over=false;const lost=()=>{if(over)return;console.error('Chrome went away while drawing');ff?.kill();ch.kill();process.exit(1)};ws.onclose=lost;ch.on('exit',lost);const w={};ws.onmessage=m=>{const d=JSON.parse(m.data);w[d.id]?.(d)};
const call=(method,params={})=>new Promise((r,j)=>{const i=++id;w[i]=d=>d.error||d.result?.exceptionDetails?j(new Error(JSON.stringify(d).slice(0,900))):r(d.result);ws.send(JSON.stringify({id:i,method,params}))});
const ev=e=>call('Runtime.evaluate',{expression:e,returnByValue:true,awaitPromise:true});
const grab=async t=>{await ev(`draw(${t})`);return Buffer.from((await call('Page.captureScreenshot',{format:'jpeg',quality:96})).data,'base64')};
try{await call('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});await ev('Promise.all([document.fonts.ready,...[...document.images].map(i=>i.decode())])');
if(mode=='s')for(const t of a)fs.writeFileSync(`s_${t}.jpg`,await grab(t));
if(mode=='v'){ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-vf',VF,'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',a[2]],{stdio:['pipe','inherit','inherit']});for(let f=+a[0];f<+a[1];f++)if(!ff.stdin.write(await grab(f/30)))await new Promise(r=>ff.stdin.once('drain',r));ff.stdin.end();const code=await new Promise(r=>ff.on('close',r));if(code)throw new Error(`ffmpeg exited with ${code}`)}
}catch(e){console.error(e.message);process.exitCode=1}
over=true;ws.close();ch.kill();ch.on('exit',()=>{fs.rmSync(`${dir}/prof${process.pid}`,{recursive:true,force:true,maxRetries:5,retryDelay:200});process.exit()})
