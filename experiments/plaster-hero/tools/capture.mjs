// Conner Ward via Opus 5.6 2026
// node capture.mjs OUT.mp4 : 14 s at 60 fps, fixed time step, one page screenshot per frame
import {createRequire} from 'module';import {spawn} from 'child_process';const {chromium}=createRequire('/Users/conner/dev/skeuo-ui/')('playwright-core');
const out=process.argv[2],FPS=60,SEC=14;
const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:1440,height:900},deviceScaleFactor:4/3});
await p.goto('file:///Users/conner/dev/bas-web-plaster-hero/experiments/plaster-hero/index.html?manual&q=0');await p.addStyleTag({content:'.wall canvas{transition:none!important}'});await p.evaluate(()=>__plaster.ready);
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',''+FPS,'-c:v','mjpeg','-i','-','-c:v','libx264','-crf','19','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
const K=[[0,.15,.35],[2.2,.45,.4],[3.6,.72,.45],[5.5,.62,.4],[7,.55,.6],[9,.35,.35],[10.5,.6,.3],[12.2,.3,.5],[14,.78,.4]];   // pointer: t,x,y
const SC=[[0,0],[3.4,0],[5,1],[6.9,1],[8.4,2],[10.2,2],[11.8,3],[14,3]];
const L=(k,t)=>{let i=0;while(i<k.length-2&&t>k[i+1][0])i++;const a=k[i],c=k[i+1];let f=Math.min(1,(t-a[0])/(c[0]-a[0]));f=f*f*(3-2*f);return a.slice(1).map((v,j)=>v+(c[j+1]-v)*f)};
await p.evaluate(()=>{for(let i=0;i<30;i++)__plaster.step(1/30)});
for(let i=0;i<FPS*SEC;i++){const t=i/FPS,[x,y]=L(K,t),[s]=L(SC,t);
 await p.evaluate(([x,y,s,dt])=>{const P=__plaster;P.scroll(s);P.pointer(x*1440,y*900);P.step(dt);P.draw()},[x,y,s,1/FPS]);
 const j=await p.screenshot({type:'jpeg',quality:96});if(!ff.stdin.write(j))await new Promise(r=>ff.stdin.once('drain',r))}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();
