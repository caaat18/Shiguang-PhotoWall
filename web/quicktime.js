// Offline fallback for browsers without a working canvas recorder.
// Self-contained QuickTime movie, intra-frame JPEG samples, optional PCM audio.
async function stillMovie(surface,tick,seconds,sound){
 const fps=12,frames=seconds*fps,samples=[],lengths=[];
 const word=n=>Uint8Array.of(n>>>8,n),uint=n=>Uint8Array.of(n>>>24,n>>>16,n>>>8,n);
 const nums=(...values)=>new Uint8Array(values.flatMap(v=>[v>>>24,v>>>16,v>>>8,v]));
 const empty=n=>new Uint8Array(n);
 const atom=(tag,...parts)=>new Blob([uint(8+new Blob(parts).size),tag,...parts]);
 const full=(tag,...parts)=>atom(tag,uint(0),...parts);
 const brand=atom('ftyp','qt  ',uint(0),'qt  ');
 const matrix=nums(65536,0,0,0,65536,0,0,0,1073741824);
 const mvhd=full('mvhd',nums(0,0,600,seconds*600,65536),word(256),empty(10),matrix,empty(24),uint(3));
 let bytes=0;
 for(let i=0;i<frames;i++){
  checkpoint();tick(i/(frames-1));
  let jpeg=await within(new Promise(ok=>surface.toBlob(ok,'image/jpeg',.82)),12000,'画面编码超时');
  if(!jpeg?.size||jpeg.type!=='image/jpeg')throw Error('此浏览器不支持兼容视频编码');
  samples.push(jpeg);lengths.push(jpeg.size);bytes+=jpeg.size;
  progress((i+1)/frames)
 }
 checkpoint();
 const start=brand.size+8,videoBytes=bytes;
 function track(audio,width,height,rate,count,entry,offset){
  const tkhd=atom('tkhd',nums(7,0,0,audio?2:1,0,seconds*600),empty(12),word(audio?256:0),word(0),matrix,nums(width*65536,height*65536));
  const mdhd=full('mdhd',nums(0,0,rate,count,0));
  const handler=full('hdlr','mhlr',audio?'soun':'vide',empty(13));
  const dinf=atom('dinf',full('dref',uint(1),atom('url ',uint(1))));
  const stbl=atom('stbl',full('stsd',uint(1),entry),
   full('stts',nums(1,count,1)),full('stsc',nums(1,1,count,1)),
   full('stsz',nums(audio?2:0,count),audio?empty(0):nums(...lengths)),full('stco',nums(1,offset)));
  const minf=atom('minf',audio?full('smhd',uint(0)):atom('vmhd',uint(1),empty(8)),dinf,stbl);
  return atom('trak',tkhd,atom('mdia',mdhd,handler,minf))
 }
 let w=surface.width,h=surface.height;
 const visual=atom('jpeg',empty(6),word(1),empty(16),word(w),word(h),nums(72*65536,72*65536,0),word(1),empty(32),word(24),word(65535));
 let tracks=[track(false,w,h,fps,frames,visual,start)];
 if(sound){
  let rate=44100,count=rate*seconds,pcm=new DataView(new ArrayBuffer(count*2));
  let left=sound.getChannelData(0),right=sound.numberOfChannels>1?sound.getChannelData(1):left;
  for(let i=0;i<count;i++){
   let j=Math.floor(i*sound.sampleRate/rate)%left.length;
   pcm.setInt16(i*2,Math.round(32767*clamp((left[j]+right[j])/2,-1,1)),true)
  }
  let audio=atom('sowt',empty(6),word(1),empty(8),word(1),word(16),empty(4),uint(rate*65536));
  tracks.push(track(true,0,0,rate,count,audio,start+videoBytes));samples.push(pcm.buffer)
 }
 return new Blob([brand,atom('mdat',...samples),atom('moov',mvhd,...tracks)],{type:'video/quicktime'})
}
