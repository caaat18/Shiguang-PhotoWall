function size(c,edge,video=false){
 let a=video&&!s.follow?(s.portrait?9/16:16/9):outputAspect(),k=video?2:1;
 c.width=k*Math.round(edge*Math.min(1,a)/k);c.height=k*Math.round(edge/Math.max(1,a)/k)
}
function dims(c){return [c.width,c.height-(s.footer?Math.round(c.width*.068):0)]}
function box(z,w,h){
 let x=Math.round(z.x*w),y=Math.round(z.y*h);
 return [x,y,Math.round(z.r*w)-x,Math.round(z.b*h)-y]
}
const edgeCanvas=canvas(28,28);
function photo(c,im,w,h,edit=[1,.5,.5]){
 if(w<=0||h<=0)return;
 edit=edit.map((v,i)=>clamp(v,i?0:.5,1));let r=im.width/im.height,q=clamp(w/h,r*(1-s.stretch/100),r*(1+s.stretch/100));
 if(r>1)q=Math.max(1,q);if(r<1)q=Math.min(1,q);
 let tw=Math.max(1,Math.round(Math.min(w,h*q)*edit[0])),th=Math.max(1,Math.round(Math.min(h,w/q)*edit[0])),x=Math.round((w-tw)*edit[1]),y=Math.round((h-th)*edit[2]);
 if((w!==tw||h!==th)&&s.extend){
  let small=edgeCanvas,ctx=small.getContext('2d');ctx.drawImage(im,0,0,28,28);
  for(let [src,left,width] of [[0,0,x],[27,x+tw,w-tw-x]])if(width>0)c.drawImage(small,src,0,1,28,left,y,width,th);
  for(let [src,top,height] of [[0,0,y],[27,y+th,h-y-th]])if(height>0){
   c.drawImage(small,0,src,28,1,x,top,tw,height);
   if(x)c.drawImage(small,0,src,1,1,0,top,x,height);
   if(w>x+tw)c.drawImage(small,27,src,1,1,x+tw,top,w-x-tw,height)
  }
 }
 c.drawImage(im,x,y,tw,th)
}
function gradient(c,x,y,r,b,colors,horizontal=s.material){
 let g=c.createLinearGradient(x,y,horizontal?r:x,horizontal?y:b);
 colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g
}
function letters(w,h,year=s.year){
 let rects=zones(year).filter(z=>z.inside).map(z=>box(z,w,h)),path=new Path2D();
 for(let a of rects)path.rect(...a);
 let x=Math.min(...rects.map(a=>a[0])),y=Math.min(...rects.map(a=>a[1])),r=Math.max(...rects.map(a=>a[0]+a[2])),b=Math.max(...rects.map(a=>a[1]+a[3]));
 return {rects,path,x,y,r,b}
}
function digitLayer(c,w,h,year=s.year){
 if(s.layout===7)return;
 let {rects,path,x,y,r,b}=letters(w,h,year),k=s.style,radius=Math.max(1,w/300),cols=colors();c.save();
 if(cols.join()==='#fb7099,#ffaa7e,#fedc46')cols=['#fb7099','#fd8c8d','#ffaa7e','#ffc566','#fedc46'];
 let mask=new Path2D(path);mask.rect(0,0,w,h);
 function border(color,width){c.save();c.clip(mask,'evenodd');c.lineWidth=2*width;c.strokeStyle=color;c.stroke(path);c.restore()}
 if(images.length&&s.layout>0&&s.layout<6){
  if(s.layout>=4||current().length<rects.length){c.fillStyle=s.layout===4?'#08111d78':'#08111d36';c.fill(mask,'evenodd')}
  if(s.layout>=4||current().length<rects.length)border('#ffffffdb',Math.max(1,Math.round(w/480)))
  c.restore();return
 }
 if([3,4,5].includes(k)){
  let [l,m,v]=[['#3c4656','#a7b4c5','#ffffff'],['#82551f','#dda856','#fff9d6'],['#813e3d','#de9996','#fff0e6']][k-3];cols=[l,m,v,m,l,m,v,m]
 }
 if(s.stroke)border(s.ink,Math.max(1,Math.round(w*s.stroke/1000)))
 if([1,2,9].includes(k)){
  let blur=canvas(64,40);blur.getContext('2d').drawImage(c.canvas,0,0,64,40);
  c.save();c.clip(path);c.drawImage(blur,0,0,w,h);blur.width=1;c.restore();c.globalAlpha*=k===1?.58:k===2?.39:.21
 }
 if(k===6||k===7){c.shadowColor=k===6?s.c2:'#090c14';c.shadowBlur=radius*(k===6?6:2);if(k===7)c.shadowOffsetX=c.shadowOffsetY=radius*3}
 c.fillStyle=k===11?s.solid:gradient(c,x,y,r,b,cols);c.fill(path);c.restore();
 c.save();c.clip(path);
 if(k===10){
  let field=canvas(720,280),f=field.getContext('2d'),p=f.createImageData(720,280);
  f.fillStyle=gradient(f,0,0,512,1,cols,true);f.fillRect(0,0,512,1);
  let src=new Uint32Array(f.getImageData(0,0,512,1).data.buffer),dest=new Uint32Array(p.data.buffer);
  for(let j=0;j<280;j++)for(let i=0;i<720;i++){
   let a=i/719,b=j/279,t=(s.material?a:b)+.21*Math.sin(9*a+4*b)+.09*Math.cos(14*b-4*a);
   dest[j*720+i]=src[Math.floor(511*clamp(t,0,1))]
  }
  f.putImageData(p,0,0);
  c.drawImage(field,x,y,r-x,b-y);field.width=1
 }
 if(k===8){
  let grain=canvas(180,180),p=grain.getContext('2d'),data=p.createImageData(180,180),seed=26;
  for(let i=0;i<data.data.length;i+=4){seed=(seed*16807)%2147483647;data.data[i]=data.data[i+1]=data.data[i+2]=seed%2?255:0;data.data[i+3]=seed%70}
  p.putImageData(data,0,0);c.fillStyle=c.createPattern(grain,'repeat');c.fillRect(x,y,r-x,b-y)
 }
 if(k===6){c.fillStyle='#10101bbe';c.fill(path)}
 if(k===2){c.fillStyle=gradient(c,x,y,r,b,['#ffffff55','#45678922','#ffffff44','#08111d44','#ffffff66'],!s.material);c.fill(path)}
 if([1,2,6,7,9].includes(k)){c.lineWidth=radius*.9;c.strokeStyle='#ffffffa0';c.stroke(path)}
 c.restore()
}
function startFrame(surface,plan,photos=images){
 let c=surface.getContext('2d'),[w,h]=dims(surface);
 c.fillStyle=photos.length?s.bg:'#363b44';c.fillRect(0,0,w,h);
 if(photos.length&&s.layout===2){c.fillStyle=gradient(c,0,0,w,h,colors());c.fillRect(0,0,w,h)}
 if(photos.length&&s.layout===3){
  let im=(cover||photos[plan[0]?.id]||photos[0]).img,ext=s.extend,stretch=s.stretch;
  try{s.extend=true;s.stretch=0;photo(c,im,w,h)}finally{s.extend=ext;s.stretch=stretch}
  let blur=canvas(Math.max(1,Math.round(w*.23)),Math.max(1,Math.round(h*.23)));blur.getContext('2d').drawImage(c.canvas,0,0,w,h,0,0,blur.width,blur.height);c.drawImage(blur,0,0,w,h);blur.width=1;c.fillStyle='#0007';c.fillRect(0,0,w,h)
 }
 if(plan.length&&s.extend&&!whole()&&(s.layout===0||s.layout>=4)&&(plan.length<zones().filter(z=>!z.inside||s.layout>=4).length+6||s.sort===14||s.layout===4)){
  let wash=canvas(plan.length,1),g=wash.getContext('2d');
  plan.slice().sort((a,b)=>a.x-b.x).forEach((z,i)=>{g.fillStyle=hex(photos[z.id].mean.map(v=>v*.64));g.fillRect(i,0,1,1)});
  c.drawImage(wash,0,0,w,h)
 }
 return c
}
function cell(c,z,im){
 let [w,h]=dims(c.canvas),[x,y,a,b]=box(z,w,h);if(a<1||b<1)return;
 let gap=Math.max(0,Math.min(a-1,b-1,Math.round(w*s.gap/6938))),pad=Math.floor(gap/2);
 c.save();c.translate(x+pad,y+pad);photo(c,im,a-gap,b-gap,z.edit);c.restore()
}
function finish(c,year=s.year,show=true){
 let [w,h]=dims(c.canvas);
 if(show)textLayer(c,w,h,year);
 if(s.footer){
  let bar=c.canvas.height-h;c.fillStyle='#14161c';c.fillRect(0,h,w,bar);c.fillStyle='white';c.textBaseline='middle';c.font='600 '+w*.019+'px sans-serif';c.fillText(s.caption||year+'   /   MY YEAR IN PHOTOS',w*.024,h+bar/2,w*.45);
  c.fillStyle='#d4d7df';c.font=w*.013+'px sans-serif';c.fillText(stats().slice(0,4).filter(t=>t[1]!=='—').map(t=>t.join(' ')).join('    ·    '),w*.505,h+bar/2,w*.39);
  (recs[0]||colors()).forEach((v,i)=>{c.fillStyle=v;c.beginPath();c.arc(w*(.91+i*.022),h+bar/2,w*.008,0,Math.PI*2);c.fill()})
 }
}
function draw(canvas,plan,show=true,year=s.year){
 let c=startFrame(canvas,plan);
 for(let z of plan){
  let p=images[z.id],gray=s.layout===5&&!z.inside,key=[s.tone,s.strength,gray].join();
  if(p.key!==key){if(p.processed&&p.processed!==p.img)p.processed.width=1;p.processed=tone(p.img,gray);p.key=key}
  cell(c,z,p.processed)
 }finish(c,year,show)
}
async function full(canvas,plan){
 let old=cover,source=cover||images[plan[0]?.id],c,[w,h]=dims(canvas);
 try{
  if(s.layout===3&&source)cover={img:await scaled(source.file,Math.max(w,h))};
  c=startFrame(canvas,plan)
 }finally{if(cover&&cover!==old)cover.img.width=1;cover=old}
 for(let [i,z] of plan.entries()){
  checkpoint();let p=images[z.id],edge=Math.max(1,Math.ceil(Math.max((z.r-z.x)*w,(z.b-z.y)*h)*1.25));
  let im,adj;
  try{
   im=edge<=Math.max(p.img.width,p.img.height)?p.img:await scaled(p.file,isAppleTouch?Math.min(edge,4096):edge);
   adj=tone(im,s.layout===5&&!z.inside);cell(c,z,adj)
  }catch(e){throw Error('无法绘制「'+p.file.name+'」，请检查原图是否仍可读，或降低分辨率。')}
  finally{if(adj&&adj!==im)adj.width=1;if(im&&im!==p.img)im.width=1}
  progress((i+1)/plan.length);
  if(i%8===0)await pause()
 }finish(c)
}
