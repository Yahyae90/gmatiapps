// Renders teaser.html frame by frame, builds the soundtrack with audio.py, then encodes both with ffmpeg.  Usage: node render.js <out.mp4> [frames-dir]
const {chromium}=require('playwright');const {execFileSync}=require('child_process');const fs=require('fs');const path=require('path');
const out=process.argv[2]||path.join(__dirname,'maidan-investment-teaser.mp4');
const dir=process.argv[3]||path.join(require('os').tmpdir(),'teaser-frames');
const FPS=30,DUR=10;
(async()=>{fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true});
 const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:1080,height:1920},deviceScaleFactor:1})).newPage();
 const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file://'+path.join(__dirname,'teaser.html')+'?render');await p.evaluate(()=>window.ready);
 for(let i=0;i<FPS*DUR;i++){await p.evaluate(t=>window.seek(t),i/FPS);
   await p.screenshot({path:path.join(dir,String(i).padStart(4,'0')+'.png'),clip:{x:0,y:0,width:1080,height:1920}});}
 await b.close();if(errs.length)console.log('page errors',errs);
 const wav=path.join(dir,'audio.wav');
 execFileSync('python3',[path.join(__dirname,'audio.py'),wav]);          // music bed + sound effects
 execFileSync('ffmpeg',['-y','-loglevel','error','-framerate',String(FPS),'-i',path.join(dir,'%04d.png'),'-i',wav,
   '-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-preset','slow','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out]);
 console.log('wrote',out);})();
