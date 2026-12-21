let savedSources=[],singleTarget,dirty=false,autosaveEnabled=true,restorePending=true;
function packageState(){return {version:2,s,plans}}
function autosave(files){
 if(!db||!autosaveEnabled||restorePending)return;if(files){let sources=[...images.map(p=>p.file),cover?.file,music];if(sources.length!==savedSources.length||sources.some((v,i)=>v!==savedSources[i])){dirty=true;savedSources=sources}}clearTimeout(saveTimer);saveTimer=setTimeout(flush,250)
}
function flush(){
 if(!db||!autosaveEnabled||restorePending)return;
 try{let tx=db.transaction('work','readwrite'),store=tx.objectStore('work');store.put(packageState(),'state');
 if(dirty){store.put(images.map(p=>p.file),'files');store.put(cover?.file||null,'cover');store.put(music,'music');dirty=false}
 tx.onabort=()=>{dirty=true;notice('自动保存失败，请手动保存工程')}
 }catch{notice('浏览器存储不可用，请手动保存工程')}
}
window.addEventListener('pagehide',flush);document.addEventListener('visibilitychange',()=>{if(document.hidden)flush()});
async function boot(){
 plans=[[],[],[]];update();let req;
 try{req=indexedDB.open('ShiguangWeb2026',1)}catch{restorePending=false;notice('请手动保存工程');return}
 req.onupgradeneeded=()=>req.result.createObjectStore('work');
 req.onerror=()=>{restorePending=false;notice('本机自动保存不可用，请手动保存工程')};
 req.onsuccess=async()=>{
  db=req.result;let store=db.transaction('work').objectStore('work');
  try{
   let [state,files,bg,song]=await Promise.all(['state','files','cover','music'].map(k=>new Promise((ok,no)=>{let r=store.get(k);r.onsuccess=()=>ok(r.result);r.onerror=no})));
   if(!working&&!images.length&&state&&files?.length)await job('恢复上次工程',()=>restore(state,files,bg,song,false))
  }catch{notice('无法恢复上次工程')}finally{restorePending=false;if(images.length&&past.length)autosave(true)}
 }
}
function download(blob,name){
 if(!blob)throw Error('当前浏览器无法导出此尺寸，请降低分辨率');
 let a=el('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
function saveProject(){
 let files=[...images.map(p=>p.file),cover?.file,music],parts=files.map(f=>f?{n:f.name,t:f.type,m:f.lastModified,l:f.size}:null);
 let header=new TextEncoder().encode(JSON.stringify({...packageState(),parts})),size=new DataView(new ArrayBuffer(4));size.setUint32(0,header.length);
 download(new Blob(['SGW2',size,header,...files.filter(Boolean)],{type:'application/octet-stream'}),'拾光_'+s.year+'.sgweb')
}
async function restore(data,files,bg,song,keep=true){
 let loaded=[];
 for(let f of files){checkpoint();loaded.push(await decode(f));progress(loaded.length/files.length)}
 let back=bg?await decode(bg,1800):null,ns={...defaults,...data.s},ps=data.plans;
 if(!Array.isArray(ps)||ps.length!==3||!ps[ns.plan]||!Number.isInteger(ns.year)||ns.year<1000||ns.year>9999||![0,1,2].includes(ns.lines)||!layouts[ns.layout])throw Error('工程参数无效');
 for(let p of ps)for(let z of p){
  if(!loaded[z.id]||![z.x,z.y,z.r,z.b].every(v=>Number.isFinite(v)&&v>=-.001&&v<=1.001)||z.r<=z.x||z.b<=z.y)throw Error('照片位置无效')
 }
 for(let k of ['edge','quality','seconds','size','margin','stretch','gap','stroke','aspect','rw','rh'])if(!Number.isFinite(ns[k]))throw Error('画布参数无效');
 ns.stretch=clamp(ns.stretch,0,20);
 if(ns.aspect<0||ns.aspect>7||ns.rw<=0||ns.rh<=0||ns.edge>12000||ns.edge<160||ns.seconds<1||ns.seconds>60||ns.quality<0||ns.quality>2||!tones[ns.tone]||!effects[ns.motion])throw Error('工程参数超出范围');
 for(const key of ['title','signature'])if(typeof ns[key]!=='string'||ns[key].length>200)throw Error('标题或署名无效');
 for(const k of ['titleFont','signFont'])if(!Number.isInteger(ns[k])||!faces[ns[k]])ns[k]=defaults[k];
 // Before 2.1.1 option 0 also denoted black text for non-empty titles.
 if(ns.title.trim()&&ns.titleFont===0)ns.titleFont=1;
 if(keep)remember();s=ns;plans=ps;images=loaded;cover=back;music=song||null;zoom=1;pan=[0,0];update(true)
}
async function openProject(file){
 if((await file.slice(0,4).text())!=='SGW2'){
  let data=JSON.parse(await file.text());if(!Array.isArray(data.paths)||!Array.isArray(data.plans))throw Error('请选择 .sgweb 或 Windows .sgwall 工程');
  openDialog('关联 Windows 原图');dialog.append(el('p','请重新选择工程引用的 '+data.paths.length+' 张照片，可选择包含这些原图的文件夹。'));
  function select(folder){
   let input=el('input');input.type='file';input.multiple=true;if(folder)input.webkitdirectory=true;input.onchange=()=>{closeDialog();job('关联原图',()=>relink(data,[...input.files]))};input.click()
  }
  dialog.append(line(cancel(),button('选择照片',()=>select(false)),button('选择文件夹',()=>select(true),'primary')));return
 }
 let len=new DataView(await file.slice(4,8).arrayBuffer()).getUint32(0);if(len>16000000)throw Error('工程头过大');
 let pos=8+len,d=JSON.parse(await file.slice(8,pos).text()),files=d.parts.map(v=>{if(!v)return null;
 let start=pos;pos+=v.l;return new File([file.slice(start,pos)],v.n,{type:v.t,lastModified:v.m})});
 if(pos!==file.size)throw Error('工程不完整');let song=files.pop(),bg=files.pop();await restore(d,files,bg,song)
}
function relink(d,files){
 let name=p=>p.split(/[\\/]/).pop().toLowerCase(),find=p=>{let a=files.filter(f=>name(f.name)===name(p));if(a.length!==1)throw Error('缺少原图或文件名重复 · '+name(p));return a[0]};
 let list=d.paths.map(find),ns=structuredClone(defaults);
 for(let k of Object.keys(ns))if(k in d&&typeof ns[k]===typeof d[k]&&typeof ns[k]!=='object')ns[k]=d[k];
 Object.assign(ns,{adaptive:d.adaptive,year:+d.year,aspect:[7,1,2,3,4,5,6,0][d.canvas||0],rw:d.cw||3,rh:d.ch||2,sort:d.mode,margin:d.sides||4,x:d.dx||0,y:d.dy||0,material:d.direction||0,plan:d.index,motion:d.animation||0,c1:d.colors[0],c2:d.colors[1],c3:d.colors[2],random:d.shuffleReveal!==false,hero:Math.max(0,d.paths.indexOf(d.cover)),regions:Object.fromEntries(d.paths.map((p,i)=>[i,d.regions?.[p]||0]))});
 let ps=d.plans.map(plan=>plan.map(z=>({id:d.paths.indexOf(z.p),x:z.box[0]/6938,y:z.box[1]/3800,r:z.box[2]/6938,b:z.box[3]/3800,lock:!!z.lock,edit:z.edit})));
 if(ns.titleFont===6||ns.signFont===6)notice('本机字体路径无法跨设备读取，已用系统字体替代');
 let old=s;try{s=ns;let bars=zones().filter(z=>z.inside);for(let z of ps.flat())z.inside=bars.some(t=>t.x<=(z.x+z.r)/2&&(z.x+z.r)/2<t.r&&t.y<=(z.y+z.b)/2&&(z.y+z.b)/2<t.b)}finally{s=old}
 return restore({s:ns,plans:ps},list,d.cover&&d.layout===3?find(d.cover):null,d.music?files.find(f=>name(f.name)===name(d.music)):null)
}
function library(mode='manage'){
 if(!images.length)return;openDialog(mode==='cover'?'选择主照片':mode==='regions'?'分配照片区域':'管理照片',true);
 let ids=new Set(),g=el('div',undefined,'grid'),count=el('small',''),tags=['自动','上方','数字之间','下方','数字内部','第 1 位','第 2 位','第 3 位','第 4 位'];
 if(whole())tags[2]='中间';
 function paint(){count.textContent='已选 '+ids.size+' / '+images.length;[...g.children].forEach((b,i)=>b.classList.toggle('active',ids.has(i)))}
 images.forEach((p,i)=>{
  let b=button('',()=>{if(mode==='cover'){remember();cover=p;closeDialog();update(true);return}if(ids.has(i))ids.delete(i);else ids.add(i);paint()});
  let thumb=canvas(116,76),q=Math.min(116/p.img.width,76/p.img.height);thumb.style.height='76px';thumb.getContext('2d').drawImage(p.img,(116-p.img.width*q)/2,(76-p.img.height*q)/2,p.img.width*q,p.img.height*q);b.append(thumb);b.title=p.file.name;
  if(mode==='regions')b.append(el('small',tags[s.regions[i]||0]));g.append(b)
 });dialog.append(g,count);paint();
 let buttons=line(cancel());
 if(mode!=='cover'){
  buttons.prepend(button('全选',()=>{if(ids.size===images.length)ids.clear();else images.forEach((_,i)=>ids.add(i));paint()}));
  if(mode==='regions'){
   let sel=el('select'),allowed=whole()?[0,1,2,3]:[1,2,3].includes(s.layout)?[0,5,6,7,8]:[4,5].includes(s.layout)?[0,1,2,3,4]:[0,1,2,3];
   for(let i of allowed)sel.add(new Option(tags[i],i));
   buttons.append(sel,button('应用',()=>{if(!ids.size||!unlock())return;remember();for(let id of ids)s.regions[id]=+sel.value;s.sort=14;closeDialog();generate()},'primary'))
  }else buttons.append(button('移除选中',()=>remove(ids),'primary'))
 }dialog.append(buttons)
}
function remove(ids){
 if(!ids.size||!unlock())return;remember();let regions={},newImages=[],hero=images[s.hero];
 images.forEach((p,i)=>{if(!ids.has(i)){regions[newImages.length]=s.regions[i]||0;newImages.push(p)}});
 images=newImages;s.regions=regions;s.hero=Math.max(0,images.indexOf(hero));closeDialog();generate()
}
async function importFiles(files){
 if(!files.length||!unlock())return;
 await job('正在读取照片',async()=>{
  let key=f=>f.name+'|'+f.size+'|'+f.lastModified,seen=new Set(images.map(p=>key(p.file))),fresh=[],bad=0;
  for(let [i,f] of files.entries()){
   checkpoint();progress((i+1)/files.length);
   if(seen.has(key(f))||!(/image\//.test(f.type)||/\.(jpe?g|png|webp|heic|avif)$/i.test(f.name)))continue;
   try{fresh.push(await decode(f));seen.add(key(f))}catch{bad++}
  }
  if(!fresh.length)throw Error('没有可新增的照片');remember();images=images.concat(fresh);generate();if(bad)notice('跳过 '+bad+' 张不可读的照片')
 })
}
function pickSingle(target){singleTarget=target;$('single').click()}
function input(id,fn){$(id).onchange=e=>{let files=[...e.target.files];e.target.value='';if(files.length)fn(files)}}
input('photos',importFiles);input('folder',importFiles);
input('single',([f])=>job('正在读取照片',async()=>{let p=await decode(f,singleTarget==='cover'?1800:432);remember();if(singleTarget==='cover')cover=p;else{if(cover===images[singleTarget])cover=p;images[singleTarget]=p;}update(true)}));
input('music',([f])=>{remember();music=f;update(true,false)});
input('project',([f])=>job('打开工程',()=>openProject(f)));
$('import').onclick=()=>$('photos').click();$('dir').onclick=()=>$('folder').click();
$('new').onclick=()=>{if(images.length&&!confirm('新建会替换自动保存的进度，继续吗？'))return;remember();releaseRecent();s=structuredClone(defaults);images=[];cover=music=null;generate()};
$('open').onclick=()=>$('project').click();$('save').onclick=saveProject;
$('undo').onclick=()=>back(past,future);$('redo').onclick=()=>back(future,past);
$('shuffle').onclick=()=>{remember();generate(true)};$('manage').onclick=()=>library();
function theme(light){document.body.classList.toggle('light',light);$('theme').textContent=light?'深色':'浅色';try{localStorage.setItem('light',light?'1':'0')}catch{}}
try{theme(localStorage.getItem('light')==='1')}catch{}
$('theme').onclick=()=>theme(!document.body.classList.contains('light'));
$('more').onclick=()=>{openDialog('拾光照片墙');let a=el('div',undefined,'stack');for(let id of ['new','open','save','dir','redo','theme'])a.append(button($(id).textContent,()=>{closeDialog();$(id).click()}));dialog.append(a,cancel())};
document.onkeydown=e=>{
 if(working||dialog.open||['INPUT','SELECT'].includes(e.target.tagName))return;
 if(e.ctrlKey||e.metaKey){let k={i:'import',s:'save',o:'open',z:e.shiftKey?'redo':'undo',y:'redo'}[e.key.toLowerCase()];if(k){e.preventDefault();$(k).click()}}
};
document.ondragover=e=>{e.preventDefault();stage.classList.add('drag')};document.ondragleave=()=>stage.classList.remove('drag');
document.ondrop=async e=>{
 e.preventDefault();stage.classList.remove('drag');if(working||dialog.open)return;
 let entries=[...e.dataTransfer.items].map(i=>i.webkitGetAsEntry?.()).filter(Boolean),files=[];
 async function read(entry){if(entry.isFile)files.push(await new Promise((ok,no)=>entry.file(ok,no)));else{let r=entry.createReader();while(true){let a=await new Promise((ok,no)=>r.readEntries(ok,no));if(!a.length)break;for(let x of a)await read(x)}}}
 try{if(entries.length)for(let entry of entries)await read(entry);else files=[...e.dataTransfer.files];await importFiles(files)}catch{notice('请使用导入文件夹按钮')}
};
