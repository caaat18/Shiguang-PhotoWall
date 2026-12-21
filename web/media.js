const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i])),hex=a=>'#'+a.map(v=>clamp(Math.round(v),0,255).toString(16).padStart(2,'0')).join('');
function hsl([r,g,b]){
 let M=Math.max(r,g,b),m=Math.min(r,g,b),d=M-m,l=(m+M)/510;
 return [d?((r===M?(g-b)/d:g===M?(b-r)/d+2:(r-g)/d+4)+6)%6/6:0,d?d/(255-Math.abs(M+m-255)):0,l]
}
function palette(){
 if(!images.length)return [];
 let all=images.map(i=>i.rgb).sort((a,b)=>a[0]-a[2]-b[0]+b[2]),centers=[all[0],all[Math.floor((all.length-1)/2)],all.at(-1)],groups;
 for(let j=0;j<7;j++){
  groups=[[],[],[]];for(let c of all){let costs=centers.map(k=>dist(c,k));groups[costs.indexOf(Math.min(...costs))].push(c)}
  centers=groups.map((g,i)=>g.length?[0,1,2].map(k=>sum(g.map(c=>c[k]))/g.length):centers[i])
 }
 let main=centers[groups.indexOf(groups.slice().sort((a,b)=>b.length-a.length)[0])];
 function tint(c,l,offset=0){
  let [h,v]=hsl(c),a=clamp(v*1.3,.38,.88)*Math.min(l,1-l);
  return hex([0,8,4].map(n=>{let k=(n+12*(h+offset+1))%12;return 255*(l-a*Math.max(-1,Math.min(k-3,9-k,1))) }))
 }
 return [centers.map((c,j)=>tint(c,[.44,.63,.75][j])),[.36,.56,.79].map((l,i)=>tint(main,l,(i-1)*.07)),centers.reverse().map((c,j)=>tint(c,[.73,.61,.46][j],.5))]
}
async function metadata(file){
 let out={date:file.lastModified||0};
 try{
  let bytes=await file.slice(0,262144).arrayBuffer(),d=new DataView(bytes),start=0;
  if(d.getUint16(0)===0xffd8){for(let i=2;i+12<d.byteLength&&d.getUint8(i)===255;){if(d.getUint16(i)===0xffe1&&d.getUint32(i+4)===0x45786966){start=i+10;break}i+=2+d.getUint16(i+2)}}
  let le=d.getUint16(start)===0x4949,u=i=>d.getUint16(start+i,le),v=i=>d.getUint32(start+i,le);
  if(u(2)!==42)return out;
  function tags(n){
   let res={};if(!n)return res;
   for(let j=0;j<Math.min(500,u(n));j++){
    let i=n+2+j*12,k=u(i),type=u(i+2),count=v(i+4),p=v(i+8);
    if(type===2&&count<512)res[k]=new TextDecoder().decode(new Uint8Array(bytes,start+(count<=4?i+8:p),count)).replaceAll('\0','').trim();
    if(type===4)res[k]=p;
    if(type===5&&count<=3)res[k]=Array.from({length:count},(_,j)=>v(p+j*8)/v(p+j*8+4))
   }return res
  }
  let root=tags(v(4)),ex=tags(root[34665]),gps=tags(root[34853]),date=String(ex[36867]||root[306]||'').replace(/^(\d{4}):(\d\d):(\d\d) /,'$1-$2-$3T');
  if(Number.isFinite(Date.parse(date))){out.date=Date.parse(date);out.taken=true}
  out.camera=root[272];out.lens=ex[42036];if(ex[37386])out.mm=Math.round(ex[37386][0]*10)/10+' mm';
  if(gps[2]&&gps[4]){
   let coord=([x,y,z],dir)=>(x+y/60+z/3600)*(['S','W'].includes(dir)?-1:1),lat=coord(gps[2],gps[1]),lon=coord(gps[4],gps[3]),k=Math.cos(lat*Math.PI/180),best=.25;
   for(let [x,y,name] of cities){if(Math.abs(x-lat)>.5)continue;let t=(x-lat)**2+((y-lon)*k)**2;if(t<best){best=t;out.city=name}}
  }
 }catch{}return out
}
const canvas=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h});
async function scaled(file,edge){
 let im=new Image(),url=URL.createObjectURL(file);im.src=url;
 try{await within(im.decode(),30000,'读取照片超时 · '+file.name);let f=Math.min(1,edge/Math.max(im.width,im.height)),c=canvas(Math.max(1,Math.round(im.width*f)),Math.max(1,Math.round(im.height*f)));
 let ctx=c.getContext('2d');if(!ctx)throw Error('图片内存不足，请减小尺寸');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(im,0,0,c.width,c.height);return c
 }finally{URL.revokeObjectURL(url);im.src=''}
}
async function decode(file,edge=mobileDevice?320:432){
 let img=await scaled(file,edge),c=canvas(12,12).getContext('2d');c.drawImage(img,0,0,12,12);
 let pix=c.getImageData(0,0,12,12).data,list=[];c.canvas.width=1;
 for(let i=0;i<pix.length;i+=4)list.push([pix[i],pix[i+1],pix[i+2]]);
 let mean=g=>[0,1,2].map(k=>sum(g.map(v=>v[k]))/g.length),[r,g,b]=mean(list),sat=p=>Math.max(...p)-Math.min(...p),rgb=mean(list.sort((x,y)=>sat(y)-sat(x)).slice(0,36));
 return {img,file,r:img.width/img.height,mean:[r,g,b],rgb,color:hex(rgb),heat:(r-b)*.7+(rgb[0]-rgb[2])*.3,hue:hsl(rgb)[0],light:.299*r+.587*g+.114*b,...await metadata(file)}
}
function stats(){
 let dates=images.filter(p=>p.taken).map(p=>new Date(p.date)).sort((a,b)=>a-b),fmt=d=>[d.getFullYear(),d.getMonth()+1,d.getDate()].map(x=>String(x).padStart(2,'0')).join('.'),places=[...new Set(images.map(p=>p.city).filter(Boolean))];
 function popular(k){let m=new Map();for(let p of images)if(p[k])m.set(p[k],(m.get(p[k])||0)+1);return [...m].sort((a,b)=>b[1]-a[1]).slice(0,3).map(a=>a[0]).join('、')||'—'}
 return [['照片',images.length],['拍摄日期',dates.length?fmt(dates[0])+' – '+fmt(dates.at(-1)):'—'],['月份',new Set(dates.map(d=>d.getMonth())).size||'—'],['城市估算',places.length||'—'],['最近城市',places.join('、')||'—'],['常用相机',popular('camera')],['常用镜头',popular('lens')],['常用焦段',popular('mm')]]
}
function tone(im,gray,mono=false){
 if(!gray&&(!s.tone||!s.strength))return im;
 let c=canvas(im.width,im.height).getContext('2d',{willReadFrequently:true});c.drawImage(im,0,0);
 let p=c.getImageData(0,0,im.width,im.height),d=p.data,f=mono?0:s.strength/100,[gain,bias,sat]=[[1,[0,0,0],1],[1.16,[-9,1,10],.77],[.88,[38,42,40],.78],[.9,[36,22,6],.72],[1,[0,0,0],1],[1,[0,0,0],.25],[.97,[-7,9,28],.53]][s.tone];
 let gold=[[7,9,14],[255,230,164],[146,97,40]];
 for(let j=0;j<d.length;j+=4){
  let l=.299*d[j]+.587*d[j+1]+.114*d[j+2];
  for(let k=0;k<3;k++){let v=d[j+k],q=s.tone===4?(l<127?gold[0][k]+(gold[2][k]-gold[0][k])*l/127:gold[2][k]+(gold[1][k]-gold[2][k])*(l-127)/128):clamp((l+(v-l)*sat)*gain+bias[k],0,255);d[j+k]=v+(q-v)*f}
  if(gray)d[j]=d[j+1]=d[j+2]=.299*d[j]+.587*d[j+1]+.114*d[j+2]
 }c.putImageData(p,0,0);return c.canvas
}
