// Keep one generated result accessible until replaced. Sharing files requires a fresh tap.
const isAppleTouch=/iP(hone|ad|od)/.test(navigator.userAgent)||navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1;
const mobileDevice=isAppleTouch||/Android/.test(navigator.userAgent);
const downloadHint=isAppleTouch?'在 Safari 下载列表或「文件」App 的「下载」中查看。':'在浏览器的下载列表中查看。';
let recent=null;
function canSend(files){
 try{return !!(navigator.share&&navigator.canShare?.({files}))}catch{return false}
}
function releaseRecent(){
 if(recent){URL.revokeObjectURL(recent.url);recent=null}
 $('recent').hidden=true
}
function saveResult(blob,name,items=[]){
 if(!blob?.size)throw Error('生成的文件为空，请重试');
 releaseRecent();
 const file=new File([blob],name,{type:blob.type.split(';')[0]});
 const files=items.length?items.map(([n,b])=>new File([b],n,{type:b.type})):[file];
 recent={file,url:URL.createObjectURL(file),files};
 $('recent').hidden=false;
 const auto=!(mobileDevice&&canSend(files));
 if(auto){
  try{download(file,name)}catch{resultPanel();return}
 }
 if(mobileDevice)resultPanel(auto);
 else notice('已请求下载 '+name+'。'+downloadHint)
}
function resultPanel(auto=false){
 if(!recent)return;
 const {file,files,url}=recent;
 const video=file.type.startsWith('video/'),picture=file.type.startsWith('image/');
 openDialog('生成完成');
 let title=el('div',file.name,'filename'),info=el('p',auto?'已请求下载。'+downloadHint:downloadHint);
 dialog.append(title);
 if(mobileDevice&&(video||picture)){
  let view=el(video?'video':'img');view.className='resultPreview';
  if(video){view.controls=true;view.playsInline=true;view.preload='metadata'}
  view.src=url;view.onerror=()=>{view.hidden=true};dialog.append(view)
 }
 const actions=el('div',undefined,'stack');
 let save=button('下载'+(files.length>1?' ZIP':''),()=>{
  try{download(file,file.name);info.textContent='已请求下载。'+downloadHint}
  catch{info.textContent='下载受限，请打开原文件或使用系统分享。'}
 },'primary');
 if(canSend(files)){
  let share=button(isAppleTouch?'存入相册 / 分享':'系统分享 / 保存',async()=>{
   share.disabled=true;
   try{
    await navigator.share({files});
    info.textContent='请在所选应用中查看。未保存时可再次下载。'
   }catch(e){
    info.textContent=e.name==='AbortError'?'已取消，可重新选择保存方式。':'无法调用系统分享，请点「下载」。'+downloadHint
   }finally{share.disabled=false}
  },'primary');
  actions.append(share);save.className='';
  if(isAppleTouch&&!auto)info.textContent='在系统菜单选择「'+(video?'存储视频':'存储图像')+'」。没有此选项时可下载到「文件」。'
 }else if(isAppleTouch&&picture)info.textContent+=' 也可以长按图片保存。';
 actions.append(save);
 if(video||picture){
  const link=el('a','打开原文件','btn');link.href=url;link.target='_blank';link.rel='noopener';link.style.textDecoration='none';actions.append(link)
 }
 actions.append(button('完成',closeDialog));
 dialog.append(info,actions)
}
$('recent').onclick=()=>resultPanel();
function within(task,ms,message){
 let timer;
 return Promise.race([task,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error(message)),ms)})]).finally(()=>clearTimeout(timer))
}
function exportFailure(e,retry,smaller,alternative,altLabel="改用兼容视频 · MOV"){
 if(cancelled)return;
 openDialog('未能导出');
 let text=el('p',e.message||'请检查存储空间和照片是否仍可读取。');
 let actions=el('div',undefined,'stack');
 actions.append(button('重试',()=>{closeDialog();retry()},'primary'));
 if(smaller)actions.append(button('降低分辨率重试',()=>{closeDialog();smaller()}));
 if(alternative)actions.append(button(altLabel,()=>{closeDialog();alternative()}));
 actions.append(button('返回编辑',closeDialog));dialog.append(text,actions)
}
