// Built-in designs are loaded on demand from the standalone HTML.
const faces=[
 ['模板数字','sans-serif'],['黑体','"PingFang SC","Microsoft YaHei",sans-serif'],
 ['宋体','"Songti SC",SimSun,serif'],['楷体','Kaiti,"Kaiti SC",STKaiti,serif'],
 ['仿宋','FangSong,STFangsong,serif'],['等宽','monospace'],['系统默认','system-ui'],
 ['马善政书法','SGbrush,serif'],['站酷快乐','SGhappy,sans-serif'],['龙藏手写','SGpen,serif']
];
const fontTasks=new Map();
function loadFonts(){
 return Promise.all([s.titleFont,s.signEnabled?s.signFont:0].filter(i=>i>=7&&faces[i]).map(i=>{
  if(!fontTasks.has(i)){
   let face=faces[i][1].split(',')[0];
   fontTasks.set(i,document.fonts.load('32px '+face,'摄影总结').then(a=>{
    if(!a.length)throw Error('字体不可用');
    if(!working&&(s.titleFont===i||s.signFont===i))update()
   }).catch(()=>notice(faces[i][0]+' 加载失败，已使用系统字体')))
  }
  return fontTasks.get(i)
 }))
}
const isCustom=()=>s.layout===6&&(!!s.title.trim()||!!s.titleFont);
function setTitle(key,value){
 let switchLayout=s.layout!==6&&(key==='title'&&value.trim()||key==='titleFont'&&value);
 if(switchLayout&&!whole()&&!unlock()){panel();return}
 remember();s[key]=value;
 // Template digits use the year field. A custom title needs a text font.
 if(key==='titleFont'&&value===0)s.title='';
 if(key==='title'&&value&&!s.titleFont)s.titleFont=1;
 if(switchLayout){
  let wasPage=whole();s.layout=6;
  if(!wasPage)return generate()
 }
 update()
}
function titlePanel(f,pct,add){
 if(s.layout===7){add(button('显示年份',()=>setting('layout',6)));return}
 let input=field(tools,s,'title','自定义标题','text',v=>setTitle('title',v.trim()));
 input.placeholder='留空使用年份';input.maxLength=60;
 let names=faces.map(item=>item[0]);
 field(tools,s,'titleFont','标题字体',names,v=>setTitle('titleFont',v));
 if(isCustom())add(button('恢复模板数字  '+s.year,()=>setTitle('titleFont',0)));
 if(s.layout!==6&&(s.title||s.titleFont))add(button('将标题叠加到满版拼图',()=>setting('layout',6)));
 let y=String(s.year);
 f('lines','格式',isCustom()?['单行','双行','竖排']:['单行  '+y,'双行  '+y.slice(0,2)+' / '+y.slice(2),'竖排']);
 if([0,6].includes(s.layout))pct('opacity','标题不透明度',0,100);
 pct('size','大小',15,150);
 if(s.lines){
  let {width,height}=titleBounds();
  for(let [key,name,v] of [['topMargin','上下留白',height],['verticalMargin','左右留白',width]]){
   let e=f(key,name,'number',0,47,'%');
   if(s[key]<0){e.value='';e.placeholder=Math.round(50*(1-v))+' 自动'}
  }
  if(s.topMargin>=0||s.verticalMargin>=0)add(button('恢复自动留白',()=>{
   if(!whole()&&!unlock())return;remember();s.topMargin=s.verticalMargin=-1;whole()?update():generate()
  }))
 }
 pct('x','水平位置',-100,100);pct('y','垂直位置',-100,100);
 if([0,6].includes(s.layout)){
  f('stroke','描边','number',0,12,'‰');f('ink','描边颜色','color');
  if(isCustom()){
   field(tools,{fill:s.style===11?0:s.material+1},'fill','标题填充',['纯色','纵向渐变','横向渐变'],v=>{
    remember();s.style=v?0:11;if(v)s.material=v-1;update()
   });
   if(s.style!==11){
    const row=line();for(let k of ['c1','c2','c3']){let e=el('input');e.type='color';e.value=s[k];e.onchange=()=>setting(k,e.value);row.append(e)}add(row)
   }
  }else f('style','数字材质',styles);
  if(s.style===11)f('solid','文字颜色','color')
 }
 f('signEnabled','显示署名','checkbox');
 if(s.signEnabled){
  let name=f('signature','署名','text');name.maxLength=60;name.placeholder='例如 猫吃鱼';
  let choice=f('signFont','署名字体',faces.map(a=>a[0]));choice.options[0].hidden=true;
  pct('signSize','署名大小',1,35);pct('signOpacity','署名不透明度',0,100);
  f('signFill','署名填充',['纯色','横向渐变','纵向渐变']);
  f('signColor',s.signFill?'起始色':'署名颜色','color');if(s.signFill)f('signEnd','结束色','color');
  pct('signX','水平偏移',-100,100);pct('signY','垂直偏移',-100,100)
 }
 if(s.layout===6)add(button('隐藏文字',()=>setting('layout',7)))
}
function rowsOfText(value,lines){
 let chars=typeof Intl.Segmenter==='function'?Array.from(new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(value),v=>v.segment):Array.from(value);
 if(lines===2)return chars;
 if(lines===1&&chars.length>1){
  let n=Math.ceil(chars.length/2);
  return [chars.slice(0,n).join(''),chars.slice(n).join('')]
 }
 return [value]
}
function measureWords(ctx,index,lines,maxW,maxH){
 let family=faces[index||1]?.[1]||'sans-serif',setFont=px=>ctx.font=(index>=7?'400 ':'700 ')+px+'px '+family;
 setFont(100);
 let measures=lines.map(t=>ctx.measureText(t));
 let ascent=Math.max(1,...measures.map(m=>m.actualBoundingBoxAscent||0)),descent=Math.max(0,...measures.map(m=>m.actualBoundingBoxDescent||0));
 let height=ascent+descent,step=height+13;
 let width=Math.max(1,...measures.map(m=>(m.actualBoundingBoxLeft+m.actualBoundingBoxRight)||m.width));
 let total=height+(lines.length-1)*step,scale=Math.min(maxW/width,maxH/total);
 setFont(scale*100);
 return {width:width*scale,height:total*scale,paint(x,y,stroke=false){
  lines.forEach((t,i)=>{
   let m=measures[i],dx=(Number.isFinite(m.actualBoundingBoxLeft)?m.actualBoundingBoxLeft-m.actualBoundingBoxRight:-m.width)*.5;
   ctx[stroke?'strokeText':'fillText'](t,x+scale*dx,y+scale*(ascent+i*step))
  })
 }}
}
function textLayer(c,w,h,year=s.year){
 if(s.layout===7)return;
 let center,bottom;
 const overlay=s.layout===0||s.layout===6;
 c.save();c.textAlign='left';c.textBaseline='alphabetic';
 if(isCustom()){
  let text=s.title.trim()||String(year),rows=rowsOfText(text,s.lines);
  let pad=w*s.stroke/1000+1,area=titleBounds();
  let mw=s.lines&&s.verticalMargin>=0?area.width*w:w*Math.min(.96,(s.lines===2?.44:1-s.margin*.02)*s.size/100);
  let mh=s.lines&&s.topMargin>=0?area.height*h:h*Math.min(.95,[.38,.68,.84][s.lines]*s.size/100);
  let t=measureWords(c,s.titleFont,rows,Math.max(1,mw-2*pad),Math.max(1,mh-2*pad));
  let x=pad+(w-t.width-2*pad)*(.5+s.x/200),y=pad+(h-t.height-2*pad)*(.5+s.y/200);
  center=x+t.width/2;bottom=y+t.height;
  c.globalAlpha=s.opacity/100;
  if(s.stroke){c.lineWidth=2*w*s.stroke/1000;c.lineJoin='round';c.strokeStyle=s.ink;t.paint(center,y,true)}
  c.fillStyle=s.style===11?s.solid:gradient(c,x,y,x+t.width,bottom,colors());
  t.paint(center,y)
 }else{
  let {x,r,b}=letters(w,h,year);center=(x+r)/2;bottom=b;
  if(!overlay||s.opacity>0){
   c.globalAlpha=overlay?s.opacity/100:1;
   digitLayer(c,w,h,year)
  }
 }
 c.restore();
 if(!s.signEnabled||!s.signature.trim()||!s.signOpacity)return;
 c.save();c.textAlign='left';c.textBaseline='alphabetic';c.globalAlpha=s.signOpacity/100;
 let mark=measureWords(c,s.signFont,[s.signature.trim()],w*.94,Math.min(w,h)*s.signSize/100);
 let x=clamp(center+(w-mark.width)*s.signX/200,mark.width/2,w-mark.width/2);
 let y=clamp(bottom+Math.min(w,h)*.025+h*s.signY/100,0,h-mark.height-1);
 c.fillStyle=s.signFill?gradient(c,x-mark.width/2,y,x+mark.width/2,y+mark.height,[s.signColor,s.signEnd],s.signFill===1):s.signColor;
 mark.paint(x,y);c.restore()
}
