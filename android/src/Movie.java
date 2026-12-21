package cn.shiguang.photowall;
import android.graphics.*;
import android.media.*;
import android.os.ParcelFileDescriptor;
import android.net.Uri;
import java.io.*;
import java.nio.*;
import java.util.*;
import static cn.shiguang.photowall.Wall.*;

class Movie {
 final Wall wall;final int mode,w,h,rw,rh;final Bitmap image,pic;
 final Canvas cv; final Paint paint=new Paint(3);
 Bitmap next,ambient,raw; Path digits;String music;
 final ArrayList<Rect> boxes=new ArrayList<>();ArrayList<Float> beats=new ArrayList<>();
 ColorMatrixColorFilter gray;
 Movie(Wall wall,int m,int width,int height,boolean full,String song,int seconds)throws Exception{
  this.wall=wall;w=width;h=height;mode=m;music=song;
  rw=Math.min(width,Math.round(height*wall.outputRatio()));rh=wall.bodyHeight(rw);
  if((wall.overlay()||wall.type.signEnabled&&!wall.type.signature.isEmpty()&&wall.layout!=7&&mode!=2)&&(mode==0||mode==1||mode==2||mode==4||mode==6||mode>=8)){
   raw=wall.render(wall.choice,rw,full,true);
   pic=raw.copy(Bitmap.Config.ARGB_8888,true);
   wall.annotations(new Canvas(pic),raw,wall.digits(rw,rh),rw,rh);
  }else pic=wall.render(wall.choice,rw,full);
  ambient=Bitmap.createScaledBitmap(pic,22,12,true);
  image=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);cv=new Canvas(image);
  ArrayList<Cell> sorted=new ArrayList<>(wall.plan());
  if(mode==1&&wall.shuffleReveal){
   ArrayList<ArrayList<Cell>> groups=new ArrayList<>();
   for(int i=0;i<4;i++)groups.add(new ArrayList<>());
   for(Cell c:sorted)groups.get((c.box.centerX()>=W/2f?1:0)+(c.box.centerY()>=H/2f?2:0)).add(c);
   for(ArrayList<Cell> group:groups)Collections.shuffle(group);
   sorted.clear();
   while(sorted.size()<wall.plan().size()){
    Collections.shuffle(groups);
    for(ArrayList<Cell> group:groups)if(!group.isEmpty())sorted.add(group.remove(group.size()-1));
   }
  }else if(mode==1)sorted.sort(Comparator.comparingLong(c->wall.photos.get(c.id).date));
  else sorted.sort(Comparator.comparingDouble(c->c.box.left+c.box.top));
  for(Cell c:sorted){Rect r=new Rect();RectF b=c.box;
   r.set(Math.round(b.left*rw/W),Math.round(b.top*rh/H),Math.round(b.right*rw/W),Math.round(b.bottom*rh/H));if(!r.isEmpty())boxes.add(r);}
  digits=wall.digits(rw,rh);
  if(mode==1&&raw==null){
   // Copy only the persistent parts. Avoid sampling half-pixel seams between tiles.
   next=pic.copy(Bitmap.Config.ARGB_8888,true);Canvas base=new Canvas(next);
   Paint dark=new Paint();dark.setColor(0xff161a23);
   if(wall.layout==0){
    base.drawRect(0,0,rw,rh,dark);base.clipPath(digits);base.drawBitmap(pic,0,0,null);
   }else for(Rect r:boxes)base.drawRect(r,dark);
  }
  if(mode==7||(mode==2&&raw==null&&wall.layout!=7)){
   Wall other=Wall.load(wall.cr,wall.save(),cache(wall));other.photos=wall.photos;
   if(mode==7)other.year=wall.year==9999?1000:wall.year+1;
   else{other.layout=1;other.bg=0xff161a23;}
   if(mode!=7||!wall.overlay())other.generate(false);next=other.render(other.choice,rw,full);
  }
  if(mode==5){ColorMatrix matrix=new ColorMatrix();matrix.setSaturation(0);gray=new ColorMatrixColorFilter(matrix);}
  if(mode==6){
   if(song.isEmpty())throw new IOException("请选择 M4A 音乐");
   MediaExtractor ex=new MediaExtractor();
   try{audio(ex);long last=-300000;double avg=0;
    while(ex.getSampleTime()>=0&&ex.getSampleTime()<seconds*820000L){
     long size;if(android.os.Build.VERSION.SDK_INT>=28)size=ex.getSampleSize();else size=ex.readSampleData(ByteBuffer.allocate(16384),0);
     if(size>avg*1.04&&ex.getSampleTime()-last>220000){last=ex.getSampleTime();beats.add(last/(seconds*1000000f));}
     avg=.85*avg+.15*size;if(!ex.advance())break;
    }
   }finally{ex.release();}
  }
 }
 static Map<String,Photo> cache(Wall w){Map<String,Photo> map=new HashMap<>();for(Photo p:w.photos)map.put(p.uri,p);if(w.background!=null)map.put(w.background.uri,w.background);return map;}
 static float ease(float f){float v=Math.max(0,Math.min(1,f));return v*v*(3-2*v);}
 void frame(float t){
  paint.setColorFilter(null);paint.setAlpha(255);cv.drawBitmap(ambient,null,new Rect(0,0,w,h),paint);cv.drawColor(0x98000000);
  cv.save();cv.translate((w-rw)/2,(h-pic.getHeight())/2);
  if(mode==3){
   Rect biggest=boxes.get(0);for(Rect b:boxes)if(b.width()*b.height()>biggest.width()*biggest.height())biggest=b;
   float s=1+4*(1-ease(t/.9f));cv.translate(rw/2f,rh/2f);cv.scale(s,s);
   float x=Math.max(rw/(2*s),Math.min(rw-rw/(2*s),biggest.centerX())),y=Math.max(rh/(2*s),Math.min(rh-rh/(2*s),biggest.centerY()));cv.translate(-x,-y);
  }
  if(mode==5){paint.setColorFilter(gray);cv.drawBitmap(pic,0,0,paint);paint.setColorFilter(null);paint.setAlpha(Math.round(255*ease(t/.85f)));}
  cv.drawBitmap(mode==1&&raw==null&&t<.98f?next:pic,0,0,paint);paint.setAlpha(255);
  if(mode==7){paint.setAlpha(Math.round(255*ease((t-.32f)*3)));cv.drawBitmap(next,0,0,paint);}
  if(mode==2&&(raw!=null||wall.layout==7)){
   paint.setAlpha(Math.round(255*(1-ease((t-.12f)/.66f))));
   if(raw!=null)cv.drawBitmap(raw,0,0,paint);
   else{paint.setColor(paint.getAlpha()<<24|0x161a23);cv.drawRect(0,0,rw,rh,paint);}
  }else if(mode==2){cv.save();cv.clipPath(digits);paint.setAlpha(Math.round(255*(1-ease((t-.12f)/.66f))));if(wall.layout==0)cv.drawBitmap(next,0,0,paint);else cv.drawColor(paint.getAlpha()<<24|0x161a23);cv.restore();}
  if(t<.98f&&(mode==0||mode==1||mode==4||mode==6||mode>=8)){
   paint.setColor(0xff161a23);
   if(mode!=1||raw!=null)for(Rect r:boxes)cv.drawRect(r,paint);
   int i=0;
   for(Rect r:boxes){
    float f=i/(float)boxes.size(),start=mode==6&&beats.size()>2?beats.get((int)(f*beats.size())):f*.72f;
    float span=mode==6?.15f:.25f;
    if(mode>=8){span=.39f;start=.56f*f;}
    if(mode==8){span=.66f;start=.22f*f;}
    if(mode==12)start=.46f*r.exactCenterX()/rw+.095f*r.exactCenterY()/rh;
    float a=ease((t-start)/span);i++;
    if(a<=0)continue;cv.save();
    if(mode==0)cv.translate((float)Math.cos(i*2.4)*w*(1-a),(float)Math.sin(i*2.4)*h*(1-a));
    if(mode==4)cv.scale((float)Math.sin(a*Math.PI/2),1,r.centerX(),r.centerY());
    if(mode==9)cv.translate(((i&1)==0?rw-r.left:-r.right)*(1-a),0);
    if(mode==10)cv.scale(1,(float)Math.sin(a*Math.PI/2),r.exactCenterX(),r.exactCenterY());
    if(mode==11||mode==13)cv.scale(a,a,r.exactCenterX(),r.exactCenterY());
    if(mode==12)cv.translate(0,(float)(.42*r.height()*(1-a)*Math.cos(a*Math.PI)));
    if(mode==13)cv.rotate((1-a)*((i&1)==0?160:-160),r.exactCenterX(),r.exactCenterY());
    paint.setAlpha(mode==1||mode==6||mode==8||mode==12?(int)(255*a):255);
    cv.drawBitmap(raw==null?pic:raw,r,r,paint);cv.restore();
   }
   if(raw!=null){
    // Recompose the actual text, including semi-transparent strokes and
    // the independent signature. A clip of the final image leaks future tiles.
    wall.annotations(cv,raw,digits,rw,rh);
   }
  }
  cv.restore();
 }
 void recycle(){
  cv.setBitmap(null);
  for(Bitmap b:new Bitmap[]{pic,raw,image,next,ambient})if(b!=null&&!b.isRecycled())b.recycle();
 }
 MediaFormat audio(MediaExtractor ex)throws Exception{
  try(ParcelFileDescriptor fd=wall.cr.openFileDescriptor(Uri.parse(music),"r")){ex.setDataSource(fd.getFileDescriptor());}
  for(int j=0;j<ex.getTrackCount();j++){MediaFormat f=ex.getTrackFormat(j);if("audio/mp4a-latm".equals(f.getString(MediaFormat.KEY_MIME))){ex.selectTrack(j);return f;}}
  throw new IOException("请选择 AAC 编码的 M4A 音乐");
 }
 int[] argb;byte[] row;
 static int limit(int v){return Math.min(255,Math.max(0,v));}
 void yuv(Image input){
  if(argb==null){argb=new int[w*2];row=new byte[w];}
  Image.Plane[] planes=input.getPlanes();ByteBuffer[] buffer={planes[0].getBuffer(),planes[1].getBuffer(),planes[2].getBuffer()};
  int[] stride={planes[0].getRowStride(),planes[1].getRowStride(),planes[2].getRowStride()};
  int step=planes[1].getPixelStride();
  for(int j=0;j<h;j+=2){
   image.getPixels(argb,0,w,0,j,w,2);
   for(int y=0;y<2;y++){
    for(int i=0;i<w;i++){int pixel=argb[y*w+i];int r=pixel>>16&255,g=pixel>>8&255,b=pixel&255;
     row[i]=(byte)(16+((66*r+129*g+25*b+128)>>8));
     if(y==0&&(i&1)==0){
      buffer[1].put(j/2*stride[1]+i/2*step,(byte)(128+((-38*r-74*g+112*b+128)>>8)));
      buffer[2].put(j/2*stride[2]+i/2*step,(byte)(128+((112*r-94*g-18*b+128)>>8)));
     }
    }
    buffer[0].position((j+y)*stride[0]);buffer[0].put(row);
   }
  }
 }
 static class Encoder {
  String name;int width,height,bitrate,format;
 }
 static Encoder encoder(int w,int h,int offset){
  MediaCodecInfo[] all=new MediaCodecList(MediaCodecList.REGULAR_CODECS).getCodecInfos();
  Set<String> seen=new HashSet<>();
  for(int align:new int[]{2,8,16})for(MediaCodecInfo codec:all)if(codec.isEncoder()){
   try{
    MediaCodecInfo.CodecCapabilities cap=codec.getCapabilitiesForType("video/avc");
    MediaCodecInfo.VideoCapabilities video=cap.getVideoCapabilities();
    if(video==null)continue;
    int width=w-w%align,height=h-h%align;
    if(!video.areSizeAndRateSupported(width,height,24))continue;
    boolean flexible=false;for(int format:cap.colorFormats)if(format==MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible)flexible=true;
    if(!flexible||!seen.add(codec.getName()+"/"+width+"/"+height)||offset-->0)continue;
    Encoder e=new Encoder();e.name=codec.getName();e.width=width;e.height=height;
    e.bitrate=video.getBitrateRange().clamp(width*height*5);
    return e;
   }catch(IllegalArgumentException ignored){}
  }
  return null;
 }
 void encode(File file,int seconds,Main.NumberFn progress)throws Exception{
  Encoder e=encoder(w,h,0);
  if(e==null||e.width!=w||e.height!=h)throw new IOException("设备不支持该视频尺寸");
  encode(file,seconds,progress,e);
 }
 void encode(File file,int seconds,Main.NumberFn progress,Encoder enc)throws Exception{

  MediaFormat format=MediaFormat.createVideoFormat("video/avc",w,h);
  int fps=24,n=seconds*fps;
  format.setInteger(MediaFormat.KEY_BIT_RATE,enc.bitrate);format.setInteger(MediaFormat.KEY_FRAME_RATE,fps);format.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
  format.setInteger(MediaFormat.KEY_COLOR_FORMAT,MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
  MediaCodec codec=null;MediaMuxer mux=null;
  MediaExtractor ex=new MediaExtractor();
  try{
   codec=MediaCodec.createByCodecName(enc.name);
   mux=new MediaMuxer(file.getPath(),MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
   int track=-1,audioTrack=-1;
   if(!music.isEmpty())audioTrack=mux.addTrack(audio(ex));
   codec.configure(format,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);codec.start();
   int i=0;boolean done=false;MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
   long tick=System.currentTimeMillis();
   while(!done){
    if(System.currentTimeMillis()-tick>45000)throw new IOException("编码器超时，请降低清晰度");
    if(i<=n){
     int slot=codec.dequeueInputBuffer(10000);
     if(slot>=0){
      if(i==n)codec.queueInputBuffer(slot,0,0,i*1000000L/fps,MediaCodec.BUFFER_FLAG_END_OF_STREAM);
      else{
       frame(i/(float)(n-1));Image input=codec.getInputImage(slot);if(input==null)throw new IOException("此设备不支持 YUV 视频编码");
       yuv(input);codec.queueInputBuffer(slot,0,w*h*3/2,i*1000000L/fps,0);
       if(i%4==0)progress.set(i*100/n);
      }
      i++;tick=System.currentTimeMillis();
     }
    }
    int out=codec.dequeueOutputBuffer(info,5000);
    if(out==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED){track=mux.addTrack(codec.getOutputFormat());mux.start();}
    else if(out>=0){
     if((info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)==0&&info.size>0)mux.writeSampleData(track,codec.getOutputBuffer(out),info);
     done=(info.flags&MediaCodec.BUFFER_FLAG_END_OF_STREAM)!=0;codec.releaseOutputBuffer(out,false);tick=System.currentTimeMillis();
    }
   }
   if(audioTrack>=0){
    ByteBuffer buf=ByteBuffer.allocate(256*1024);long offset=0,last=0;
    while(ex.getSampleTime()>=0&&offset+ex.getSampleTime()<seconds*1000000L){
     buf.clear();int size=ex.readSampleData(buf,0);if(size<0)break;
     last=offset+ex.getSampleTime();info.set(0,size,last,0);mux.writeSampleData(audioTrack,buf,info);
     if(!ex.advance()){offset=last+23000;ex.seekTo(0,MediaExtractor.SEEK_TO_CLOSEST_SYNC);}
    }
   }
   mux.stop();
  }finally{
   ex.release();
   if(codec!=null)try{codec.release();}catch(Exception ignored){}
   if(mux!=null)try{mux.release();}catch(Exception ignored){}
  }
 }
}
