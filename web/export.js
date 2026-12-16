// Store already-compressed images as a single ZIP to avoid multiple-download prompts.
async function zip(items){
 let chunks=[],directory=[],offset=0,table=Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=n&1?0xedb88320^(n>>>1):n>>>1;return n});
 function header(parts){let bytes=new Uint8Array(parts.reduce((n,v)=>n+v[0],0)),d=new DataView(bytes.buffer),i=0;for(let [len,v] of parts){if(len===4)d.setUint32(i,v,true);else d.setUint16(i,v,true);i+=len}return bytes}
 for(let [name,blob] of items){
  let filename=new TextEncoder().encode(name),crc=-1;
  for(let v of new Uint8Array(await blob.arrayBuffer()))crc=(crc>>>8)^table[(crc^v)&255];
  let props=[[2,20],[2,2048],[2,0],[2,0],[2,33],[4,~crc],[4,blob.size],[4,blob.size],[2,filename.length],[2,0]];
  let head=header([[4,0x04034b50],...props]);chunks.push(head,filename,blob);
  directory.push(header([[4,0x02014b50],[2,20],...props,[2,0],[2,0],[2,0],[4,0],[4,offset]]),filename);
  offset+=head.length+filename.length+blob.size
 }
 return new Blob([...chunks,...directory,header([[4,0x06054b50],[4,0],[2,items.length],[2,items.length],[4,sum(directory.map(d=>d.length))],[4,offset],[2,0]])],{type:'application/zip'})
}
function exportDialog(){
 openDialog('导出图片');let o={...s,batch:false},dims=el('small'),num,qual;
 let f=(k,title,type,min,max,unit)=>field(dialog,o,k,title,type,v=>{o[k]=v;measure()},min,max,unit);
 f('sizePreset','尺寸',['原始尺寸','4K','8K','自定义']);num=f('edge','长边','number',160,12000,'px');dialog.append(dims);
 f('format','格式',['PNG','JPG']);qual=f('jpeg','JPG 质量','number',1,100,'%');f('batch','批量导出三套方案','checkbox');
 function measure(){num.disabled=o.sizePreset!==3;if(num.disabled)o.edge=[6938,3840,7680][o.sizePreset];num.value=o.edge;qual.disabled=!o.format;dims.textContent=Math.round(o.edge*Math.min(1,outputAspect()))+' × '+Math.round(o.edge/Math.max(1,outputAspect()))+' px'}
 measure();dialog.append(line(cancel(),button('导出',()=>{closeDialog();for(let k of ['edge','sizePreset','format','jpeg'])s[k]=o[k];autosave();output(o.batch)},'primary')))
}
$('export').onclick=exportDialog;
function output(batch=false){return job('正在从原图导出',async()=>{
 let c=canvas(1,1),items=[],date=Date.now();size(c,s.edge);
 if(!c.getContext('2d'))throw Error('画布过大，请调低长边尺寸');
 try{
  for(let i of batch?[0,1,2]:[s.plan]){
   checkpoint();$('work').textContent='正在导出方案 '+(i+1);await full(c,plans[i]);checkpoint();
   let blob=await new Promise(ok=>c.toBlob(ok,s.format?'image/jpeg':'image/png',s.jpeg/100));
   if(!blob)throw Error('导出失败，请调低长边尺寸');
   items.push(['拾光_'+s.year+'_'+date+'_方案'+(i+1)+(s.format?'.jpg':'.png'),blob])
  }
  if(batch)download(await zip(items),'拾光_'+s.year+'_三套方案.zip');else download(items[0][1],items[0][0])
 }finally{c.width=c.height=1}
})}
function frames(out){
 let mode=s.motion,[w,h]=dims(out),p=current(),raw=canvas(w,out.height),final=canvas(w,out.height),base=canvas(w,out.height),alt,tiles=p.slice();
 draw(final,p);let b=base.getContext('2d'),overlay=whole()&&s.layout!==7;
 if(overlay)draw(raw,p,false);else raw=final;
 let ease=t=>(t=clamp(t,0,1),t*t*(3-2*t));
 if(mode===1){if(s.random){
  let groups=[[],[],[],[]];for(let z of tiles)groups[Number(z.x+z.r>=1)+2*Number(z.y+z.b>=1)].push(z);
  let seed=Math.random()*4294967295;groups.forEach((a,i)=>shuffle(a,seed+i));tiles=[];
  while(groups.some(a=>a.length))for(let g of shuffle(groups,++seed))if(g.length)tiles.push(g.pop())
 }else tiles.sort((a,b)=>images[a.id].date-images[b.id].date)}
 else tiles.sort((a,b)=>mode===8?a.y-b.y:a.x*w+a.y*h-b.x*w-b.y*h);
 let rects=tiles.map(z=>box(z,w,h)).filter(r=>r[2]>0&&r[3]>0);
 b.drawImage(raw,0,0);b.fillStyle='#14171d';for(let r of rects)b.fillRect(...r);
 if(mode===2){
  alt=canvas(w,out.height);let a=alt.getContext('2d');a.drawImage(overlay?raw:final,0,0);
  if(s.layout===7)a.fillStyle='#14171d',a.fillRect(0,0,w,h);
  else if(!overlay){a.fillStyle=s.bg;a.fill(letters(w,h).path)}
 }
 if(mode===7){
  let year=s.year;try{s.year=year===9999?1000:year+1;alt=canvas(w,out.height);draw(alt,overlay?p:arrange(s.plan))}finally{s.year=year}
 }
 let hero=rects.slice().sort((a,b)=>b[2]*b[3]-a[2]*a[3])[0]||[0,0,w,h];
 return (c,t,beats)=>{
  if(t>=.98){c.drawImage(mode===7?alt:final,0,0);return}
  c.save();
  if(mode===3){
   let f=ease(t/.88),scale=1+4*(1-f)**2,ox=clamp((hero[0]+hero[2]/2)*(1-f)+w/2*f,w/(2*scale),w-w/(2*scale)),oy=clamp((hero[1]+hero[3]/2)*(1-f)+out.height/2*f,out.height/(2*scale),out.height-out.height/(2*scale));
   c.translate(w/2,out.height/2);c.scale(scale,scale);c.translate(-ox,-oy);c.drawImage(final,0,0)
  }else if(mode===5||mode===2||mode===7){
   if(mode===5){if(!alt)alt=tone(final,true,true);c.drawImage(alt,0,0)}else c.drawImage(mode===7?final:alt,0,0);
   c.globalAlpha=mode===5?ease(t/.86):mode===2?ease((t-.12)/.66):ease((t-.33)*3);c.drawImage(mode===7?alt:final,0,0)
  }else{
   c.drawImage(base,0,0);
   rects.forEach(([x,y,a,d],j)=>{
    let index=j/rects.length,start=index*(mode>=8?.56:.72),span=mode>=8?.39:.24;
    if(mode===6){start=beats.length?beats[Math.floor(index*beats.length)]:start;span=.13}
    if(mode===12)start=.46*(x+a/2)/w+.095*(y+d/2)/h;
    if(mode===8){start=.22*index;span=.66}
    let f=ease((t-start)/span);if(!f)return;
    c.save();c.translate(x+a/2,y+d/2);
    if(mode===0)c.translate(w*(1-f)*Math.cos(j*2.4),h*(1-f)*Math.sin(j*2.4));
    if(mode===9)c.translate((j%2?w-x:-x-a)*(1-f),0);
    if(mode===4)c.scale(Math.sin(f*Math.PI/2),1);
    if(mode===10)c.scale(1,Math.sin(f*Math.PI/2));
    if(mode===11||mode===13)c.scale(f,f);if(mode===13)c.rotate((1-f)*2.79*(j%2?1:-1));
    if(mode===12)c.translate(0,.42*d*(1-f)*Math.cos(f*Math.PI));
    if([1,6,8,12].includes(mode))c.globalAlpha=f;
    c.drawImage(raw,x,y,a,d,-a/2,-d/2,a,d);c.restore()
   });
   if(overlay)textLayer(c,w,h)
  }
  c.restore()
 }
}
function movie(record){
 if(!images.length)return notice('请先导入照片');
 if(s.motion===6&&!music)return notice('请先选择音乐');
 let audio=music?new AudioContext():null;
 return job(record?'正在制作视频，请保持页面在前台':'',async()=>{
 let stream,recorder,source,chunks=[],done,beats=[],tmp;
 try{
  let edge=record?[1280,1920,3840][s.quality]:896;
  size(cv,edge,true);fit();$('marks').replaceChildren();
  tmp=s.follow?cv:canvas(1,1);if(!s.follow)size(tmp,Math.floor(Math.min(cv.width/Math.min(1,outputAspect()),cv.height*Math.max(1,outputAspect()))));
  let frame=frames(tmp),c=cv.getContext('2d'),tc=tmp.getContext('2d');
  if(record){
   if(!window.MediaRecorder||!cv.captureStream)throw Error('此浏览器不支持录制，请使用新版 Chrome 或 Edge');
   stream=cv.captureStream(24)
  }
  if(music){
   await audio.resume();let buf=await audio.decodeAudioData(await music.arrayBuffer()),samples=buf.getChannelData(0),step=Math.round(buf.sampleRate*.02),last=0,energy=[];
   for(let i=0;i<s.seconds*.8;i+=.02){let n=0;for(let j=0;j<step;j+=8)n+=Math.abs(samples[(Math.floor(i*buf.sampleRate)+j)%samples.length]);energy.push([i,n-last]);last=n}
   for(let [t] of energy.sort((a,b)=>b[1]-a[1])){if(beats.every(x=>Math.abs(t-x*s.seconds)>.27))beats.push(t/s.seconds);if(beats.length>=s.seconds*2.5)break}beats.sort((a,b)=>a-b);
   source=audio.createBufferSource();source.buffer=buf;source.loop=true;
   if(record){let dst=audio.createMediaStreamDestination();source.connect(dst);stream.addTrack(dst.stream.getAudioTracks()[0])}else source.connect(audio.destination)
  }
  if(record){
   let code='42'+['001f','0028','0033'][s.quality]+(music?',mp4a.40.2':'');let type=['video/mp4;codecs=avc3.'+code,'video/mp4;codecs=avc1.'+code,'video/mp4','video/webm'].find(v=>MediaRecorder.isTypeSupported(v));
   if(!type)throw Error('当前浏览器无可用编码器');
   recorder=new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:[6000000,12000000,34000000][s.quality]});
   recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
   done=new Promise(ok=>{recorder.onstop=()=>ok(true);recorder.onerror=()=>ok(false)});
  }
  function tick(t){
   frame(tc,t,beats);if(!s.follow){c.fillStyle='#14171d';c.fillRect(0,0,cv.width,cv.height);c.drawImage(tmp,Math.floor((cv.width-tmp.width)/2),Math.floor((cv.height-tmp.height)/2))}
  }
  tick(0);checkpoint();recorder?.start(1000);source?.start();
  let start=performance.now(),t=0;
  while(t<1){await new Promise(ok=>setTimeout(ok,Math.max(1,1000/24-(performance.now()-start-t*s.seconds*1000))));checkpoint();t=Math.min(1,(performance.now()-start)/1000/s.seconds);tick(t);progress(t)}
  if(recorder){if(recorder.state==='recording')recorder.stop();if(!await done||!chunks.length)throw Error('录制失败，请降低清晰度');let mime=chunks[0].type||recorder.mimeType;download(new Blob(chunks,{type:mime}),'拾光_'+s.year+(mime.includes('mp4')?'.mp4':'.webm'))}
 }finally{if(recorder?.state==='recording')recorder.stop();stream?.getTracks().forEach(t=>t.stop());await audio?.close();if(tmp&&tmp!==cv)tmp.width=1;update()}
 },!record)
}
boot();
