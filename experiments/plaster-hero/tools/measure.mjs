// Conner Ward via Opus 5.6 2026
// node measure.mjs [w h dpr query]
import {createRequire} from 'module';const {chromium}=createRequire('/Users/conner/dev/skeuo-ui/')('playwright-core');
const [,,w='1440',h='900',d='2',q='']=process.argv;
const b=await chromium.launch({channel:'chrome',headless:process.env.HEADED?false:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist','--enable-webgl-developer-extensions']});
const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:+d});p.on('console',m=>console.log(m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file:///Users/conner/dev/bas-web-plaster-hero/experiments/plaster-hero/index.html'+q);await p.waitForFunction(()=>__plaster.stat.first>0);
const S=()=>p.evaluate(()=>{const f=a=>{a=[...a].sort((x,y)=>x-y);const q=k=>a.length?+a[Math.floor((a.length-1)*k)].toFixed(2):null;return{n:a.length,p50:q(.5),p95:q(.95),max:q(1)}};const s=__plaster.stat,r={renderer:s.renderer,timer:s.timer,firstFrameSinceNav:Math.round(s.sinceNav),bootMs:Math.round(s.first),level:__plaster.level,canvas:[__plaster.canvas.width,__plaster.canvas.height],frame:f(s.dt),gpu:f(s.gpu),frames:s.frames};s.dt.length=0;s.gpu.length=0;return r});
await p.waitForTimeout(1500);console.log('boot',JSON.stringify(await S()));
for(const st of [0,1,2,3]){await p.evaluate(s=>scrollTo(0,s*innerHeight),st);await p.waitForTimeout(1800);await S();
 for(let i=0;i<120;i++){await p.mouse.move(+w*(.5+.32*Math.sin(i*.09)),+h*(.45+.25*Math.sin(i*.13)));await p.waitForTimeout(33)}
 console.log('stage',st,JSON.stringify(await S()))}
await S();for(let i=0;i<90;i++){await p.mouse.wheel(0,-30);await p.waitForTimeout(33)}console.log('scrolling',JSON.stringify(await S()));
const a=await p.evaluate(()=>__plaster.stat.frames);await p.waitForTimeout(6000);const z=await p.evaluate(()=>__plaster.stat.frames);console.log('idle fps',((z-a)/6).toFixed(1));
await b.close();
