'use strict';
const $=id=>document.getElementById(id),cv=$('wall'),msg=t=>$('status').textContent=t;
const defaults={autoPage:true,title:'',titleFont:0,opacity:100,signature:'',signEnabled:false,signFont:1,signOpacity:100,signSize:5,signX:0,signY:0,signFill:0,signColor:'#ffffff',signEnd:'#94efcf',verticalMargin:-1,topMargin:-1,year:2026,aspect:0,rw:3,rh:2,layout:0,pattern:0,sort:0,repeat:false,gap:0,stretch:20,margin:8,size:100,x:0,y:0,lines:0,material:0,c1:'#fb7099',c2:'#ffaa7e',c3:'#fedc46',stroke:0,ink:'#ffffff',bg:'#ffffff',tone:0,hero:0,seed:27,plan:0,edge:3840,format:0,motion:0,seconds:8,solid:'#94efcf',style:0,strength:55,extend:true,footer:false,caption:'',follow:true,portrait:false,quality:1,jpeg:95,random:true,regions:{},sizePreset:1};
let s=structuredClone(defaults),images=[],cover=null,tab=0,selected=-1,plans=[],past=[],future=[],music=null,db;
const layouts=['数字外拼图','数字内 · 纯色底','数字内 · 渐变底','数字内 · 主照片','内外双拼图','内彩外黑白','满版拼图 · 叠加年份','满版拼图 · 无文字'];
const effects=['照片汇聚','时间回溯','数字揭晓','镜头拉远','多米诺翻转','色彩点亮','音乐卡点','年份跨越','渐显','飞入','翻转','缩放','波浪','旋入'];
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),sum=a=>a.reduce((t,v)=>t+v,0);
function shuffle(a,seed){for(let i=a.length-1;i>0;i--){seed=(Math.imul(1664525,seed)+1013904223)>>>0;let j=Math.floor(seed/4294967296*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function bands(ids,a,grid=false){
 let best=Infinity,fit;
 for(let flip of [false,true]){
  let q=ids.map(i=>flip?1/images[i].r:images[i].r),target=flip?1/a:a,n=q.length,mid=Math.min(n,Math.round(Math.sqrt(sum(q)/target)));
  let prefix=[0];for(let r of q)prefix.push(prefix.at(-1)+r);
  for(let m=Math.max(1,mid-3);m<=Math.min(n,mid+3);m++)for(let balanced of grid?[false]:[true,false]){
   let rows=[],penalty=0,l=0,k=1;
   for(let j=1;j<=m;j++){
    let end=Math.round(n*j/m);
    if(balanced){
     let goal=prefix[n]*j/m;
     while(k<n&&prefix[k]<goal)k++;
     end=prefix[k]-goal>goal-prefix[k-1]?k-1:k
    }
    end=clamp(end,l+1,n-m+j);let v=q.slice(l,end);
    if(grid)penalty+=sum(v.map(r=>Math.abs(Math.log(target*m/v.length/r))))/n;
    rows.push({l,v,d:grid?1:1/(prefix[end]-prefix[l])});l=end
   }
   let d=sum(rows.map(r=>r.d)),score=grid?penalty+(n%m?.18:0):Math.abs(Math.log(d*target))+.24*sum(rows.map(r=>Math.abs(Math.log(r.d*m/d))))/m;
   if(score<best){best=score;fit={rows,flip,d,natural:flip?d:1/d}}
  }
 }return fit
}
function aspect(){
 let a=[0,16/9,4/3,1,.75,9/16,s.rw/s.rh,6938/3800][s.aspect];
 if(!a&&s.adaptive)return clamp(s.adaptive,.25,4);
 if(a)return clamp(a,.25,4);
 if(!images.length||images.length>32)return 6938/3800;
 return clamp(bands(images.map((_,i)=>i),clamp(1.22*Math.exp(.65*sum(images.map(i=>Math.log(i.r)))/images.length),.65,1.8)).natural,.25,4)
}
function titleBounds(){
 let a=bodyAspect(),cols=[4,2,1][s.lines],rows=4/cols,widths=[1075,1072,1075,1075],start=Math.round(6938*s.margin/100),
 starts=s.margin===4?[274,2047,3819,5588]:widths.map((_,i)=>start+sum(widths.slice(0,i))+Math.round((6938-2*start-sum(widths))*i/3)),
 legacy=Math.abs(a-6938/3800)<1e-8&&cols===4&&!s.x&&!s.y&&s.size===100,
 space=(6938-2*starts[0]-sum(widths))/3225,unit=1565/1075,bw=cols+(cols-1)*space,bh=rows*unit+(rows-1)*.36,
 scale=Math.min(.97/bw,.96/a/bh,Math.min((1-s.margin*.02)/bw,(rows===1?.66:.84)/a/bh)*s.size/100),
 u=rows>1&&s.verticalMargin>=0?(1-s.verticalMargin/50)/bw:scale,
 v=rows>1&&s.topMargin>=0?(1-s.topMargin/50)/bh:scale*a;
 return {a,cols,rows,widths,starts,legacy,space,unit,bw,bh,u,v,width:bw*u,height:bh*v}
}
function zones(year=s.year){
 let {a,cols,rows,widths,starts,legacy,space,unit,bw,bh,u,v}=titleBounds(),
 left=(1-u*bw)*(.5+s.x/200),top=(1-v*bh)*(.5+s.y/200),out=[],prev=0;
 function add(x,y,r,b,inside=false,digit){if(r-x>1e-8&&b-y>1e-8)out.push({x,y,r,b,inside,digit})}
 for(let j=0;j<rows;j++){
  let y=legacy?1117/3800:top+j*(unit+.36)*v,b=legacy?2682/3800:y+unit*v,edge=0;add(0,prev,1,y);prev=b;
  for(let k=0;k<cols;k++){
   let i=j*cols+k,x=legacy?starts[i]/6938:left+k*(1+space)*u,d=String(year)[i],seg=['abcdef','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg'][d];
   let w=widths[i],R=w-297,dx=legacy?1/6938:u/w,dy=legacy?1/3800:v/1075;
   add(edge,y,x,b);edge=x+w*dx;
   let rect=(l,t,r,h,inner=false)=>add(x+l*dx,y+t*dy,x+r*dx,y+h*dy,inner,i);
   if(d==='7'||d==='1'){let t=d==='7'?297:0;rect(0,0,w,t,true);rect(R,t,w,1565,true);rect(0,t,R,1565);continue}
   if(d==='4'){rect(0,0,297,630,true);rect(297,0,R,630);rect(R,0,w,1565,true);rect(0,630,R,928,true);rect(0,928,R,1565);continue}
   rect(0,0,w,297,true);rect(0,1262,w,1565,true);
   if(d==='0'){rect(0,297,297,1262,true);rect(297,297,R,1262);rect(R,297,w,1262,true);continue}
   rect(0,630,w,928,true);
   for(let [t,h,L,B] of [[297,630,'f','b'],[928,1262,'e','c']]){
    let l=seg.includes(L)?297:0,r=seg.includes(B)?R:w;
    rect(0,t,l,h,true);rect(l,t,r,h);rect(r,t,w,h,true)
   }
  }add(edge,y,1,b)
 }add(0,prev,1,1);return out
}
const area=z=>(z.r-z.x)*(z.b-z.y);

const bodyAspect=()=>1/(1/aspect()-(s.footer&&s.aspect!==7?.068:0));
const outputAspect=()=>1/(1/bodyAspect()+(s.footer?.068:0));
const sorts=['均衡分散','冷色 → 暖色','暖色 → 冷色','明亮 → 暗沉','暗沉 → 明亮','随机排列','拍摄时间','四季流转','十二个月','昼夜交替','彩虹渐变','中心扩散','对角线渐变','黄金比例','自定义分区'];
const styles=['原始渐变','磨砂玻璃','液态玻璃','金属银','香槟金','玫瑰金','霓虹灯','立体浮雕','胶片颗粒','透明镂空','极光','纯色'];
const tones=['原图','电影感','日系清新','复古胶片','黑金夜景','低饱和','冷调蓝灰'];
const colors=()=>[s.c1,s.c2,s.c3],current=()=>plans[s.plan]||[];
const whole=()=>s.layout>=6||s.layout===0&&s.autoPage&&(s.pattern!==0||!s.repeat&&images.length<32);
function key(i){
 let p=images[i],dt=new Date(p.date);
 return [0,p.heat,-p.heat,-p.light,p.light,0,p.date,(dt.getMonth()+10)%12+dt.getDate()/32,dt.getMonth()+dt.getDate()/32,(dt.getHours()+19)%24+dt.getMinutes()/60,p.hue,-p.light,p.heat,0,s.regions[i]||2][s.sort]
}
function place(p){
 let x=(p.x+p.r)/2,y=(p.y+p.b)/2;
 return s.sort===11?Math.hypot(x-.5,y-.5):s.sort===12?x+.7*y:s.sort===6||s.sort===14?y*1000+x:x*1000+y
}
function layoutZone(z,ids,grid,fixed){
 if(!ids.length)return [];
 let {rows,flip,d}=fixed||bands(ids,bodyAspect()*(z.r-z.x)/(z.b-z.y),grid),t=0,result=[];
 for(let row of rows){
  let u=0,b=t+row.d/d,span=sum(row.v);
  row.v.forEach((q,j)=>{
   let r=u+(grid?1/row.v.length:q/span),[l,y,e,h]=flip?[t,u,b,r]:[u,t,r,b];
   result.push({x:z.x+l*(z.r-z.x),y:z.y+y*(z.b-z.y),r:z.x+e*(z.r-z.x),b:z.y+h*(z.b-z.y),inside:!!z.inside,id:ids[row.l+j]});u=r
  });t=b
 }return result
}
// The desktop template measures gaps in units of its 6938-pixel width.
function opening(z,a,apply=false){
 let ids=z.ids,n=ids.length,sorted=s.sort>=1&&s.sort<=4;
 if(sorted)ids.sort((i,j)=>key(i)-key(j));
 let w=z.r-z.x,h=(z.b-z.y)/a,gap=s.gap/6938,best=Infinity,choice;
 for(let flip of [false,true]){
  if(n>1&&(s.sort===6&&flip||sorted&&!flip&&w===1))continue;
  let W=flip?h:w,H=flip?w:h,v=ids.map(i=>flip?1/images[i].r:images[i].r),base=clamp(Math.round(Math.sqrt(sum(v)*H/W)),1,n);
  for(let m=Math.max(1,base-1);m<=Math.min(n,base+1);m++){
   if(H<=m*gap)continue;
   let rows=[],total=0;
   for(let k=0;k<m;k++){
    let l=Math.round(k*n/m),values=v.slice(l,Math.round((k+1)*n/m)),span=W-values.length*gap;
    if(span<=0)break;
    let d=span/sum(values);total+=d;rows.push({l,d,values})
   }
   if(rows.length!==m)continue;
   let scale=(H-m*gap)/total,q=flip?scale:1/scale,k=s.stretch/100,bound=clamp(q,1-k,1+k);
   let score=1-Math.min(q/bound,bound/q)+.035*Math.abs(Math.log(q))+.058*sum(rows.map(r=>Math.abs(r.d*m/total-1)))/m+(sorted&&!flip&&m>1?.018:0);
   if(score<best){best=score;choice={rows,scale,flip}}
  }
 }
 if(!apply)return Number.isFinite(best)?area(z)*best:area(z);
 if(!choice)return layoutZone(z,ids,false);
 let {rows,scale,flip}=choice,t=0,out=[];
 for(let row of rows){
  let b=t+row.d*scale+gap,u=0;
  row.values.forEach((q,i)=>{
   let r=u+row.d*q+gap;
   out.push({id:ids[row.l+i],inside:!!z.inside,x:z.x+(flip?t:u),r:z.x+(flip?b:r),y:z.y+a*(flip?u:t),b:z.y+a*(flip?r:b)});u=r
  });t=b
 }return out
}
function arrange(index,old){
 if(!images.length)return [];
 let seed=s.seed*1381+index*6883,rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 let ids=images.map((_,i)=>i),a=bodyAspect(),mode=s.sort,page=whole(),pat=page?s.pattern:0;
 let zz=page?[{x:0,y:0,r:1,b:1}]:zones().filter(z=>s.layout>=4||z.inside===(s.layout!==0));
 if(mode===13&&!page&&s.layout===0)zz=zz.flatMap(z=>z.r-z.x===1?[{...z,r:z.y===0?.382:.618},{...z,x:z.y===0?.382:.618}]:[z]);
 if(s.repeat)while(ids.length<Math.max(72,zz.length))ids.push(ids[ids.length%images.length]);
 shuffle(ids,seed);
 if(old?.some(z=>z.lock)&&old.length===ids.length){
  let boxes=structuredClone(old);for(let z of boxes)if(z.lock){let i=ids.indexOf(z.id);if(i>=0)ids.splice(i,1)}
  let free=boxes.filter(z=>!z.lock);if(mode!==0&&mode!==5){free.sort((p,q)=>place(p)-place(q));ids.sort((i,j)=>key(i)-key(j))}
  free.forEach((z,i)=>{z.id=ids[i];delete z.edit});return boxes
 }
 let featured=[];
 if(pat===2&&ids.length>1){
  let z=zz[0],h={...z},id=ids.splice(Math.max(0,ids.indexOf(s.hero)),1)[0],q=images[id].r,f=clamp(Math.min(q/a,a/q),ids.length===1?.57:ids.length<=3?.42:.29,.61);
  if(a>=q)z.x=h.r=f;else z.y=h.b=f;
  featured.push({...h,id})
 }
 let top=Math.min(...zones().filter(z=>z.inside).map(z=>z.y)),bottom=Math.max(...zones().filter(z=>z.inside).map(z=>z.b));
 for(let z of zz){
  z.group=z.inside?(s.layout<=3?5+z.digit:4):z.b<=top+.0001?1:z.y>=bottom-.0001?3:2;
  z.ids=[];z.weight=area(z)*(.94+.12*rand())*(z.r-z.x===1?1:z.r-z.x<.05?2.5:1.55)
 }
 const tagged=!page&&(mode===14||s.layout===4);
 if(tagged)ids.sort((i,j)=>Number(!!s.regions[j])-Number(!!s.regions[i]));
 for(let i of ids){
  let tag=tagged?s.regions[i]:0;
  let choices=tag?zz.filter(z=>mode!==14&&tag!==4?!z.inside:z.group===tag):zz;
  if(!choices.length)choices=zz;
  let score=z=>z.ids.length?(mode===13&&Math.abs(z.r-z.x-.382)<.0001?0:z.weight/(z.ids.length+.5)):1+z.weight;
  choices.reduce((l,r)=>score(l)>score(r)?l:r).ids.push(i)
 }
 const active=zz.filter(z=>z.ids.length);
 function loss(z){
  if(!page)return opening(z,a);let ar=(z.r-z.x)*a/(z.b-z.y),b=bands(z.ids,ar),q=ar/b.natural,k=s.stretch/100,bound=clamp(q,1-k,1+k);
  return area(z)*(1-Math.min(q/bound,bound/q)+.035*Math.abs(Math.log(q)))
 }
 const ordered=!page&&[1,2,3,4,6].includes(mode),origins=new Map();
 if(ordered){
  let slots=active.flatMap(z=>layoutZone(z,z.ids,false).map((p,i)=>({z,i,p}))).sort((l,r)=>place(l.p)-place(r.p));
  ids.sort((i,j)=>key(i)-key(j));
  slots.forEach(({z,i,p},k)=>{z.ids[i]=ids[k];origins.set(ids[k],(p.x+p.r)/2)})
 }
 if(active.length>1&&!tagged&&mode!==6&&ids.length<=400){
  active.forEach(z=>z.cost=loss(z));
  for(let j=0;j<Math.min(1150,16*ids.length);j++){
   let l=active[Math.floor(rand()*active.length)],r=active[Math.floor(rand()*active.length)];
   if(l===r||mode===13&&[l,r].some(z=>Math.abs(z.r-z.x-.382)<.0001))continue;
   let u=l.ids.slice(),v=r.ids.slice(),i=Math.floor(rand()*u.length),k=Math.floor(rand()*v.length);
   let near=(id,z)=>!ordered||origins.get(id)>=z.x-.145&&origins.get(id)<=z.r+.145;
   if(!near(u[i],r))continue;
   if(u.length>1&&rand()<.48)r.ids.splice(k,0,l.ids.splice(i,1)[0]);else if(near(v[k],l))[l.ids[i],r.ids[k]]=[v[k],u[i]];else continue;
   let x=loss(l),y=loss(r);
   if(x+y<l.cost+r.cost-1e-7){l.cost=x;r.cost=y}else{l.ids=u;r.ids=v}
  }
 }else if(page&&ids.length<=32&&!pat){
  let z=active[0],best=loss(z);
  for(let j=0;j<10&&best>.001;j++){let old=z.ids;z.ids=shuffle(old.slice(),seed+j);let score=loss(z);if(score<best)best=score;else z.ids=old}
 }
 let groups=active.map(z=>{
  if(!page)return {z,tiles:opening(z,a,true)};
  let fit=bands(z.ids,a*(z.r-z.x)/(z.b-z.y),pat===1);
  return {z,fit,tiles:layoutZone(z,z.ids,pat===1,fit)}
 });
 let result=groups.flatMap(g=>g.tiles);
 if(!ordered&&![0,5,13].includes(mode)&&(!tagged||mode!==14)){
  for(let group of s.layout===4?[true,false]:[null]){
   let free=result.filter(p=>group===null||p.inside===group).sort((p,q)=>place(p)-place(q)),ordered=free.map(p=>p.id).sort((i,j)=>key(i)-key(j));
   free.forEach((p,i)=>p.id=ordered[i])
  }
  // Keep the sorted sequence while adapting column and row sizes to the new photos.
  if(page&&pat!==1)result=groups.flatMap(({z,fit,tiles})=>{
   let ids=tiles.map(t=>t.id);
   for(let row of fit.rows){
    row.v=row.v.map((_,i)=>{let r=images[ids[row.l+i]].r;return fit.flip?1/r:r});
    row.d=1/sum(row.v)
   }
   fit.d=sum(fit.rows.map(r=>r.d));return layoutZone(z,ids,false,fit)
  })
 }else if(mode===0){
  for(let i=0;i<result.length;i++){
   let p=result[i],q=(p.r-p.x)*a/(p.b-p.y),near=result.slice(Math.max(0,i-80),i).sort((l,r)=>Math.hypot(l.x-p.x,l.y-p.y)-Math.hypot(r.x-p.x,r.y-p.y)).slice(0,4);
   let cost=id=>Math.abs(Math.log(images[id].r/q))+sum(near.map(n=>id===n.id?6:.32*Math.exp(-dist(images[n.id].mean,images[id].mean)/42)));
   let best=i,score=cost(p.id);
   for(let j=i+1;j<Math.min(i+180,result.length);j++){
    let b=result[j];if(tagged&&(p.inside!==b.inside)||Math.abs(Math.log(images[p.id].r/images[b.id].r))>.12)continue;
    let c=cost(b.id);if(c<score){best=j;score=c}
   }
   ;[p.id,result[best].id]=[result[best].id,p.id]
  }
 }
 return featured.concat(result)
}
