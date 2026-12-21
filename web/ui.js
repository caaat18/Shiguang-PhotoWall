let recs=[],zoom=1,pan=[0,0],cancelled=false,working=false,noticeTimer,saveTimer;
const dialog=$('dialog'),tools=$('tools'),stage=$('stage'),scene=$('scene'),pause=()=>new Promise(ok=>setTimeout(ok,0));
function notice(t){$('notice').textContent=t;$('notice').hidden=false;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('notice').hidden=true,4000)}
function checkpoint(){if(cancelled)throw Error('已取消')}
function progress(v){$('progress').value=v}
async function job(title,fn,preview=false){
 if(working)return;working=true;document.querySelectorAll('main,header').forEach(e=>e.inert=true);cancelled=false;progress(0);$('work').textContent=title;
 $('busy').className=preview?'preview':'';$('busy').hidden=false;
 try{await pause();await fn()}catch(e){console.error(e);notice(e.message||'操作失败')}finally{working=false;document.querySelectorAll('main,header').forEach(e=>e.inert=false);$('busy').hidden=true}
}
$('stop').onclick=()=>cancelled=true;
function el(tag,txt,cls){let v=document.createElement(tag);if(txt!==undefined)v.textContent=txt;if(cls)v.className=cls;return v}
function button(title,fn,cls){let v=el('button',title,cls);v.onclick=fn;return v}
function line(...nodes){let v=el('div',undefined,'line');v.append(...nodes);return v}
function openDialog(title,wide=false){for(let c of dialog.querySelectorAll('canvas'))c.width=1;dialog.replaceChildren(el('h3',title));dialog.className=wide?'wide':'';if(!dialog.open)dialog.showModal()}
dialog.addEventListener('close',()=>{if(!dialog.open){for(let c of dialog.querySelectorAll('canvas'))c.width=1;dialog.replaceChildren()}});
dialog.onclick=e=>{if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().left)dialog.close()};
const closeDialog=()=>dialog.close(),cancel=()=>button('取消',closeDialog);
function field(parent,obj,k,title,type,fn,min,max,unit){
 let row=el('div',undefined,'row'),label=el('span',title),e=el(Array.isArray(type)?'select':'input');row.append(label);
 if(Array.isArray(type))type.forEach((v,i)=>e.add(new Option(v,i)));
 else{e.type=type;if(min!=null){e.min=min;e.max=max}}
 if(type==='checkbox')e.checked=obj[k];else e.value=obj[k];
 e.setAttribute('aria-label',title);e.dataset.key=k;
 if(unit){let a=el('div',undefined,'unit');a.append(e,unit);row.append(a)}else row.append(e);
 e.onchange=()=>{
  let value=type==='checkbox'?e.checked:type==='color'||type==='text'?e.value:clamp(Math.round(Number(e.value)),min??0,max??type.length-1);
  if(obj[k]!==value)fn(value);else if(type==='number')e.value=value
 };parent.append(row);return e
}
function stateField(parent,k,title,type,min,max,unit){return field(parent,s,k,title,type,v=>setting(k,v),min,max,unit)}
function panel(){
 let pos=tools.scrollTop;tools.replaceChildren();$('fixed').replaceChildren();
 stateField($('fixed'),'year','年份','number',1000,9999);
 let aspects=['智能适配','16 ∶ 9','4 ∶ 3','1 ∶ 1','3 ∶ 4','9 ∶ 16','自定义','原模板'];
 stateField($('fixed'),'aspect','画布比例',aspects);
 $('nav').replaceChildren(...['排版','文字','样式','年度','动画'].map((t,i)=>button(t,()=>{tab=i;tools.scrollTop=0;panel()},tab===i?'active':'')));
 let add=(...x)=>tools.append(...x),f=(...args)=>stateField(tools,...args),pct=(k,t,l,h)=>f(k,t,'number',l,h,'%');
 if(tab===0){
  if(s.aspect===6)add(button('自定义  '+s.rw+' ∶ '+s.rh,customRatio));
  let n=images.filter(p=>p.r>1).length,m=images.filter(p=>p.r<1).length;
  add(el('small','横图 '+n+'　  竖图 '+m+'　  方图 '+(images.length-n-m)));
  field(tools,s,'layout','布局',layouts,v=>setting('layout',v,true));if(s.layout===0&&(images.length<32||s.pattern||!s.autoPage))f('autoPage','自动切换满版','checkbox');if([6,7].includes(s.layout)||s.layout===0&&s.autoPage)f('pattern','排版',['智能排版','整齐网格','主图突出']);
  if(s.layout!==7&&!s.lines)pct('margin','两侧间距',2,12);
  if(s.layout===3)add(button('选择背景主照片',()=>{openDialog('选择背景主照片');dialog.append(line(button('已导入照片',()=>library('cover')),button('从相册选择',()=>{closeDialog();pickSingle('cover')})),line(cancel()))}));
  f('sort','排序',sorts);if(s.layout===4||s.sort===14)add(button('分配照片区域',()=>library('regions')));
  let pair=line();for(let [k,t] of [['repeat','允许重复'],['extend','智能补边']]){let l=el('label'),e=el('input');e.type='checkbox';e.checked=s[k];e.onchange=()=>setting(k,e.checked);l.append(e,t);pair.append(l)}add(pair);
  pct('stretch','拉伸上限',0,20);f('gap','照片间距','number',0,80,'px');f('bg','背景颜色','color')
 }else if(tab===1){
  titlePanel(f,pct,add)
 }else if(tab===2){
  f('material','渐变方向',['从上到下','从左到右']);add(line(el('span','渐变色'),button('原色',()=>setColors([defaults.c1,defaults.c2,defaults.c3]))));
  let sw=line();for(let k of ['c1','c2','c3']){let e=el('input');e.type='color';e.value=s[k];e.onchange=()=>setting(k,e.value);sw.append(e)}add(sw);
  if(recs.length)add(el('small','照片取色推荐'));for(let r of recs){let b=button('',()=>setColors(r),'swatch');b.style.background='linear-gradient(90deg,'+r.join(',')+')';b.title='使用推荐色';add(b)}
  f('tone','统一色调',tones);pct('strength','调色强度',0,100)
 }else if(tab===3){
  for(let [t,v] of stats()){let l=el('div',undefined,'row'),val=el('span',v);val.style.cssText='white-space:normal;text-align:right;overflow-wrap:anywhere';l.append(el('small',t),val);add(l)}
  f('footer','底部显示年度数据','checkbox');let e=f('caption','','text');e.placeholder='自定义年度标题';e.maxLength=48;
  let bar=el('div',undefined,'colorbar');bar.style.background='linear-gradient(90deg,'+(recs[0]||colors()).join(',')+')';add(el('small','年度代表色'),bar,el('small','离线城市估算 · GeoNames / CC BY 4.0'))
 }else{
  f('motion','动画效果',effects);if(s.motion===1)f('random','随机出场','checkbox');
  f('quality','视频清晰度',['720p','1080p','4K']);f('follow','跟随画布比例','checkbox');if(!s.follow)f('portrait','竖屏 9 ∶ 16','checkbox');
  f('seconds','时长','number',3,60,'秒');add(el('small',music?.name||'无背景音乐'),line(button('选择音乐',()=>$('music').click()),button('清除',()=>{remember();music=null;update(true)})),button('预览动画',()=>movie(false)),button('导出视频',()=>movie(true),'primary'))
 }
 tools.scrollTop=pos
}
function setColors(c){remember();[s.c1,s.c2,s.c3]=c;update()}
function customRatio(){
 openDialog('自定义画布比例');let obj={rw:s.rw,rh:s.rh};
 for(let [k,t] of [['rw','宽'],['rh','高']])field(dialog,obj,k,t,'number',v=>obj[k]=v,1,10000);
 let hint=el('small','1 ∶ 4 至 4 ∶ 1');dialog.append(hint,line(cancel(),button('应用',()=>{if(obj.rw/obj.rh<.25||obj.rw/obj.rh>4){hint.style.color='#eb765a';return}if(!unlock())return;remember();Object.assign(s,obj,{aspect:6});closeDialog();generate()},'primary')))
}
function snapshot(){return {s:structuredClone(s),images:images.slice(),cover,music,plans:structuredClone(plans)}}
function remember(){past.push(snapshot());if(past.length>20)past.shift();future=[]}
function back(a,b){if(!a.length)return;b.push(snapshot());({s,images,plans,music,cover}=a.pop());update(true)}
function unlock(){return !plans.some(p=>p.some(z=>z.lock))||confirm('重新排版将解除位置锁定，继续吗？')}
function setting(k,v,fromLayoutPicker=false){
 if(k==='aspect'&&v===6){panel();customRatio();return}
 let reflow=['autoPage','aspect','pattern','layout','repeat','sort','footer'].includes(k)||(['verticalMargin','topMargin','margin','lines','year','x','y','size'].includes(k)&&!whole());
 // Changing only the overlay keeps full-page cells and their locks intact.
 if(k==='layout'&&v>=6&&whole())reflow=false;
 if(reflow&&k!=='sort'&&!unlock()){panel();return}
 remember();s[k]=v;
 if(fromLayoutPicker&&k==='layout'&&v===6){s.title='';s.titleFont=0}
 if(reflow)generate(k==='sort');else update(false,!['motion','quality','seconds','random','follow','portrait'].includes(k))
}
function generate(keep=false){
 delete s.adaptive;s.seed++;let old=keep?current():null;plans=[0,1,2].map(i=>arrange(i,old));zoom=1;pan=[0,0];update(true)
}
function update(files=false,redraw=true){
 selected=-1;if(files)recs=palette();
 $('undo').disabled=!past.length;$('redo').disabled=!future.length;
 $('count').textContent=images.length+' 张照片';for(let id of ['manage','shuffle','export'])$(id).disabled=!images.length;
 panel();
 if(redraw){
  loadFonts();size(cv,mobileDevice?1280:1920);draw(cv,current());fit();marks();
  for(let prev of $('plans').querySelectorAll('canvas'))prev.width=1;
  $('plans').replaceChildren(...plans.map((p,i)=>{
   let b=button('方案 '+(i+1),()=>{s.plan=i;update()},i===s.plan?'active':'');
   if(p.length){let c=canvas(1,1);size(c,280);draw(c,p);b.prepend(c)}else b.disabled=true;
   return b
  }))
 }
 msg(images.length?'拖动换位　·　双击调整　·　右键或长按编辑':'拖入照片或文件夹');autosave(files)
}
function fit(){
 let factor=Math.min((stage.clientWidth-6)/cv.width,(stage.clientHeight-6)/cv.height)*zoom,w=cv.width*factor,h=cv.height*factor;
 pan=pan.map((v,i)=>{let m=Math.max(0,(i?h-stage.clientHeight:w-stage.clientWidth)/2);return clamp(v,-m,m)});
 Object.assign(scene.style,{width:w+'px',height:h+'px',left:'calc(50% + '+pan[0]+'px)',top:'calc(50% + '+pan[1]+'px)'});
 $('zoom').textContent=Math.round(zoom*100)+'%'
}
new ResizeObserver(fit).observe(stage);
function magnify(f){zoom=f?clamp(zoom*f,1,10):1;fit()}
$('plus').onclick=()=>magnify(1.25);$('minus').onclick=()=>magnify(.8);$('zoom').onclick=()=>magnify(0);
stage.onwheel=e=>{e.preventDefault();magnify(e.deltaY<0?1.16:1/1.16)};
function marks(hover=-1){
 let h=dims(cv)[1]/cv.height;$('marks').replaceChildren();
 current().forEach((z,i)=>{if(!z.lock&&i!==selected&&i!==hover)return;
 let v=el('i',z.lock?'◆':'',z.lock&&i!==selected?'lock':'');
 Object.assign(v.style,{left:z.x*100+'%',top:z.y*h*100+'%',width:(z.r-z.x)*100+'%',height:(z.b-z.y)*100*h+'%'});$('marks').append(v)})
}
function hit(e){
 let r=cv.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height*cv.height/dims(cv)[1];
 return current().findIndex(z=>z.x<=x&&x<z.r&&z.y<=y&&y<z.b)
}
function swap(i,j){if(i===j||i<0||j<0)return;remember();let a=current()[i],b=current()[j];for(let k of ['id','edit'])[a[k],b[k]]=[b[k],a[k]];update()}
let drag,hold,points=new Map(),pinch;
stage.onpointerdown=e=>{
 if(e.button!==0||working)return;stage.setPointerCapture(e.pointerId);points.set(e.pointerId,[e.clientX,e.clientY]);clearTimeout(hold);
 if(points.size>1){drag=null;pinch={d:dist(...points.values()),zoom};return}
 let i=hit(e);drag={i,x:e.clientX,y:e.clientY,pan:pan.slice(),move:e.ctrlKey||e.metaKey||i<0||zoom>1&&e.pointerType==='touch'};
 if(i>=0&&e.pointerType==='touch')hold=setTimeout(()=>{drag=null;menu(i)},520)
};
stage.onpointermove=e=>{
 if(points.has(e.pointerId))points.set(e.pointerId,[e.clientX,e.clientY]);
 if(points.size===2&&pinch){zoom=clamp(pinch.zoom*dist(...points.values())/Math.max(pinch.d,1),1,10);fit();return}
 if(!drag){if(e.pointerType==='mouse')marks(hit(e));return}
 let x=e.clientX-drag.x,y=e.clientY-drag.y;if(Math.hypot(x,y)<6)return;
 clearTimeout(hold);drag.moved=true;if(drag.move){pan=[drag.pan[0]+x,drag.pan[1]+y];fit()}else marks(hit(e))
};
stage.onpointerup=e=>{
 points.delete(e.pointerId);clearTimeout(hold);let d=drag;drag=null;if(!d)return;
 let i=hit(e);if(!images.length){$('photos').click();return}
 if(d.moved){if(!d.move)swap(d.i,i);return}
 if(i===selected||i<0)selected=-1;else if(selected>=0){swap(selected,i);return}else selected=i;marks()
};
stage.onpointercancel=()=>{points.clear();drag=null;clearTimeout(hold)};stage.onpointerleave=()=>marks();
stage.ondblclick=e=>{let i=hit(e);if(i>=0)adjust(i)};stage.oncontextmenu=e=>{e.preventDefault();let i=hit(e);if(i>=0)menu(i)};
function menu(i){
 let z=current()[i];openDialog(images[z.id].file.name);let v=el('div',undefined,'stack');dialog.append(v);
 let a=(t,fn)=>v.append(button(t,()=>{closeDialog();fn()}));
 a('调整画面',()=>adjust(i));a(z.lock?'解锁':'锁定位置',()=>{remember();z.lock=!z.lock;update()});
 if([0,6,7].includes(s.layout))a('设为主图',()=>{if(!unlock())return;remember();s.autoPage=true;s.pattern=2;s.hero=z.id;generate()});
 a('设为背景主照片',()=>{if(!unlock())return;remember();cover=images[z.id];s.layout=3;generate()});
 a('替换照片',()=>pickSingle(z.id));a('移除照片',()=>remove(new Set([z.id])));a('取消',()=>{})
}
function adjust(i){
 let z=current()[i];openDialog('调整画面');let c=canvas(1,1),a=bodyAspect()*(z.r-z.x)/(z.b-z.y),edit=(z.edit||[1,.5,.5]).slice();
 c.width=Math.max(1,Math.round(640*Math.min(1,a)));c.height=Math.max(1,Math.round(640/Math.max(1,a)));dialog.append(c);
 function preview(){let ctx=c.getContext('2d');ctx.fillStyle=s.bg;ctx.fillRect(0,0,c.width,c.height);photo(ctx,images[z.id].img,c.width,c.height,edit)}
 let sliders=['缩放','水平','垂直'].map((t,k)=>{let e=field(dialog,{v:edit[k]*100},'v',t,'range',()=>{},k?0:50,100);e.oninput=()=>{edit[k]=+e.value/100;preview()};return e});
 preview();dialog.append(line(button('重置',()=>sliders.forEach((e,k)=>{e.value=k?50:100;e.oninput()})),cancel(),button('应用',()=>{remember();z.edit=edit;closeDialog();update()},'primary')))
}
