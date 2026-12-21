package cn.shiguang.photowall;
import android.content.*;
import android.graphics.*;
import android.media.ExifInterface;
import android.net.Uri;
import java.io.*;
import java.util.*;
import java.text.*;
import org.json.*;

class Wall {
 static final int W=6938,H=3800,Y=1117,B=2682;
 static final String[] MODES={"均衡分散","冷色 → 暖色","暖色 → 冷色","明亮 → 暗沉","暗沉 → 明亮","随机排列","拍摄时间","四季流转","十二个月","昼夜交替","彩虹渐变","中心扩散","对角线渐变","黄金比例","自定义分区"};
 static final String[] POS={"数字外拼图","数字内 · 纯色底","数字内 · 渐变底","数字内 · 主照片","内外双拼图","内彩外黑白","满版拼图 · 叠加年份","满版拼图 · 无文字"};
 static final String[] LOOK={"原始渐变","磨砂玻璃","液态玻璃","金属银","香槟金","玫瑰金","霓虹灯","立体浮雕","胶片颗粒","透明镂空","极光","纯色"};
 static final String[] TONES={"原图","电影感","日系清新","复古胶片","黑金夜景","低饱和","冷调蓝灰"};
 static final int[] DEFAULT={0xfffb7099,0xffffaa7e,0xfffedc46};
 final ContentResolver cr;
 final Typography type=new Typography();
 ArrayList<Photo> photos=new ArrayList<>();
 ArrayList<ArrayList<Cell>> plans=new ArrayList<>();
 boolean shuffleReveal=true,follow=true;
 int canvas=7,cw=3,ch=2,lines,pattern,size=100,dx,dy,stroke,solid=0xff94efcf,ink=Color.WHITE;
 float adaptive=Board.presets[0];
 String hero="";
 Photo background;
 Photo coverPhoto(){
  for(Photo p:photos)if(p.uri.equals(cover))return p;
  if(background!=null&&background.uri.equals(cover))return background;
  return photos.get(0);
 }
 float aspect(){return canvas==7?adaptive:canvas==6?cw/(float)ch:Board.presets[canvas];}
 float bodyRatio(){return footer&&canvas!=0?1/(1/aspect()-.069f):aspect();}
 float outputRatio(){return footer&&canvas==0?1/(1/aspect()+.069f):aspect();}
 int bodyHeight(int w){return Math.round(w/aspect())-(footer&&canvas!=0?Math.round(w*.069f):0);}
 int fitWidth(int edge){return Math.max(1,Math.round(edge*Math.min(1,outputRatio())));}
 boolean page(){return layout==6||layout==7;}
 boolean overlay(){return layout==6;}
 int sides=8,year=2026,layout,mode,style,tone,power=55,stretch=20,gap,bg=Color.WHITE,choice,seed=23;
 int[] colors=DEFAULT.clone();
 boolean horizontal,repeat,extend=true,footer;
 String caption="",cover="";
 Wall(ContentResolver resolver){cr=resolver;}
 static class Photo {
  String uri,camera="",lens="",mm="",city=""; Bitmap thumb; int orient=1,color,group;float r,heat,light,hue;long date;int month,hour;
 }
 static class Cell {
  RectF box;int id;boolean lock,inside;float scale=1,fx=.5f,fy=.5f;
  Cell(RectF b,int i,boolean in){box=b;id=i;inside=in;}
  Cell copy(){Cell c=new Cell(new RectF(box),id,inside);c.lock=lock;c.scale=scale;c.fx=fx;c.fy=fy;return c;}
 }
 static String str(String s){return s==null?"":s;}
 Bitmap decode(Photo p,int max,boolean first)throws Exception{
  Uri u=Uri.parse(p.uri);
  BitmapFactory.Options o=new BitmapFactory.Options();o.inJustDecodeBounds=true;
  try(InputStream in=cr.openInputStream(u)){BitmapFactory.decodeStream(in,null,o);}
  if(o.outWidth<1||o.outHeight<1)throw new IOException("图片格式不支持");
  int side=Math.max(o.outWidth,o.outHeight);
  if(first){
   try(InputStream in=cr.openInputStream(u)){
    ExifInterface e=new ExifInterface(in);p.orient=e.getAttributeInt("Orientation",1);
    p.camera=str(e.getAttribute("Model"));p.lens=str(e.getAttribute("LensModel"));
    double mm=e.getAttributeDouble("FocalLength",0);if(mm>0)p.mm=String.format(Locale.US,"%.1f mm",mm);
    float[] gps=new float[2];if(e.getLatLong(gps))p.city=nearest(gps);
    String date=e.getAttribute("DateTimeOriginal");if(date==null)date=e.getAttribute("DateTime");
    if(date!=null){p.date=new SimpleDateFormat("yyyy:MM:dd HH:mm:ss",Locale.US).parse(date).getTime();Calendar cal=Calendar.getInstance();cal.setTimeInMillis(p.date);p.month=cal.get(Calendar.MONTH)+1;p.hour=cal.get(Calendar.HOUR_OF_DAY);}
   }catch(Exception ignored){}
   p.r=p.orient>=5?(float)o.outHeight/o.outWidth:(float)o.outWidth/o.outHeight;
  }
  o.inJustDecodeBounds=false;o.inSampleSize=1;while(side/o.inSampleSize>=max*2)o.inSampleSize*=2;
  if(first)o.inPreferredConfig=Bitmap.Config.RGB_565;
  Bitmap bm;
  try(InputStream in=cr.openInputStream(u)){bm=BitmapFactory.decodeStream(in,null,o);}
  if(bm==null)throw new IOException("读取照片失败");
  Matrix m=new Matrix();
  switch(p.orient){case 2:m.setScale(-1,1);break;case 3:m.setRotate(180);break;case 4:m.setScale(1,-1);break;case 5:m.setRotate(90);m.postScale(-1,1);break;case 6:m.setRotate(90);break;case 7:m.setRotate(-90);m.postScale(-1,1);break;case 8:m.setRotate(-90);break;}
  float f=Math.min(1,max/(float)Math.max(bm.getWidth(),bm.getHeight()));m.postScale(f,f);
  Bitmap img=Bitmap.createBitmap(bm,0,0,bm.getWidth(),bm.getHeight(),m,true);if(img!=bm)bm.recycle();return img;
 }
 static ArrayList<String> names;
 static double[] lat,lon;
 static android.content.res.AssetManager assets;
 static synchronized String nearest(float[] gps)throws Exception{
  if(names==null){
   JSONArray rows;try(InputStream in=assets.open("cities.json")){
    ByteArrayOutputStream bytes=new ByteArrayOutputStream();byte[] data=new byte[16384];int len;
    while((len=in.read(data))>0)bytes.write(data,0,len);rows=new JSONArray(bytes.toString("UTF-8"));
   }
   lat=new double[rows.length()];lon=new double[lat.length];ArrayList<String> table=new ArrayList<>();
   for(int i=0;i<lat.length;i++){JSONArray row=rows.getJSONArray(i);lat[i]=row.getDouble(0);lon[i]=row.getDouble(1);table.add(row.getString(2));}
   names=table;
  }
  double nearest=.25,cos=Math.cos(Math.toRadians(gps[0]));String city="";
  for(int i=0;i<lat.length;i++){double dy=lat[i]-gps[0];if(Math.abs(dy)>.5)continue;double dx=(lon[i]-gps[1])*cos;double d=dx*dx+dy*dy;if(d<nearest){nearest=d;city=names.get(i);}}
  return city;
 }
 Photo read(String uri)throws Exception{
  Photo p=new Photo();p.uri=uri;p.thumb=decode(p,288,true);
  double r=0,g=0,b=0,n=0;
  for(int i=0;i<16;i++)for(int j=0;j<16;j++){
   int c=p.thumb.getPixel((2*i+1)*p.thumb.getWidth()/32,(2*j+1)*p.thumb.getHeight()/32);
   int a=Color.red(c),d=Color.green(c),e=Color.blue(c);double w=1+(Math.max(a,Math.max(d,e))-Math.min(a,Math.min(d,e)))/80.;
   r+=a*w;g+=d*w;b+=e*w;n+=w;
  }
  p.color=Color.rgb((int)(r/n),(int)(g/n),(int)(b/n));p.heat=(float)((r-b)/n);p.light=(float)((.299*r+.587*g+.114*b)/n);
  float[] hsv=new float[3];Color.colorToHSV(p.color,hsv);p.hue=hsv[0];return p;
 }
 int[] palette(int kind){
  if(photos.isEmpty())return DEFAULT.clone();
  ArrayList<Photo> sorted=new ArrayList<>(photos);sorted.sort(Comparator.comparingDouble(p->p.heat));
  int[] cols=new int[3];
  for(int j=0;j<3;j++){
   int r=0,g=0,b=0,n=0;
   for(int i=kind==1?0:j*sorted.size()/3;i<(kind==1?sorted.size():Math.max(j*sorted.size()/3+1,(j+1)*sorted.size()/3));i++){
    int c=sorted.get(i).color;r+=Color.red(c);g+=Color.green(c);b+=Color.blue(c);n++;
   }
   float[] h=new float[3];Color.RGBToHSV(r/n,g/n,b/n,h);
   h[0]=(h[0]+360+(kind==1?30*(j-1):kind==2?180:0))%360;h[1]=Math.max(.38f,Math.min(.82f,h[1]*1.3f));h[2]=.72f+.13f*j;
   cols[j]=Color.HSVToColor(h);
  }return cols;
 }
 static class Zone extends RectF{
  boolean inner;int count;
  Zone(float l,float t,float r,float b,boolean in){super(l,t,r,b);inner=in;}
  int group(){return inner?4:bottom<=Y?1:top>=B?3:2;}
 }
 int margin(){return sides==4?274:Math.round(W*sides/100f);}
 ArrayList<Zone> zones(){
  ArrayList<Zone> z=new ArrayList<>();
  int[] xs={274,2047,3819,5588},ends={1349,3119,4894,6663};int prev=0;
  if(sides!=4){
   int left=margin(),space=W-2*left-4297;
   for(int i=0;i<4;i++){
    int width=ends[i]-xs[i];
    xs[i]=left+Math.round(i*space/3f);ends[i]=xs[i]+width;left+=width;
   }
  }
  String[] segments={"abcdef","bc","abged","abgcd","fgbc","afgcd","afgecd","abc","abcdefg","abcdfg"};
  if(mode==13){z.add(new Zone(0,0,2650,Y,false));z.add(new Zone(2650,0,W,Y,false));z.add(new Zone(0,B,W-2650,H,false));z.add(new Zone(W-2650,B,W,H,false));}
  else{z.add(new Zone(0,0,W,Y,false));z.add(new Zone(0,B,W,H,false));}
  for(int i=0;i<4;i++){
   int x=xs[i],r=ends[i],a=x+297,b=r-297;int num=String.valueOf(year).charAt(i)-48;
   String seg=segments[num];z.add(new Zone(prev,Y,x,B,false));prev=r;
   if(num==7){
    z.add(new Zone(x,Y,r,1414,true));z.add(new Zone(b,1414,r,B,true));
    z.add(new Zone(x,1414,b,B,false));continue;
   }
   if(num==1){z.add(new Zone(x,Y,b,B,false));z.add(new Zone(b,Y,r,B,true));continue;}
   z.add(new Zone(x,Y,r,1414,seg.contains("a")));z.add(new Zone(x,2379,r,B,seg.contains("d")));
   if(num==0){z.add(new Zone(x,1414,a,2379,true));z.add(new Zone(b,1414,r,2379,true));z.add(new Zone(a,1414,b,2379,false));continue;}
   z.add(new Zone(x,1747,r,2045,seg.contains("g")));
   for(int j=0;j<2;j++){
    int t=j==0?1414:2045,u=j==0?1747:2379;
    boolean l=seg.contains(j==0?"f":"e"),right=seg.contains(j==0?"b":"c");
    if(l)z.add(new Zone(x,t,a,u,true));if(right)z.add(new Zone(b,t,r,u,true));
    z.add(new Zone(l?a:x,t,right?b:r,u,false));
   }
  }z.add(new Zone(prev,Y,W,B,false));return Board.transform(this,z,xs,ends);
 }
 ArrayList<Cell> plan(){return plans.get(choice);}
 double key(Photo p){
  switch(mode){case 1:case 12:return p.heat;case 2:return -p.heat;case 3:case 11:return -p.light;case 4:return p.light;case 6:return p.date;case 7:return (p.month+9)%12;case 8:return p.month;case 9:return (p.hour+19)%24;case 10:return p.hue;default:return 0;}
 }
 double location(Cell c){
  float x=c.box.centerX()/W,y=c.box.centerY()/H;
  return mode==11?Math.hypot(x-.5,y-.5):mode==12?x+.7*y:mode==6?y*1000+x:x;
 }
 void generate(boolean keep){
  ArrayList<Cell> prior=plans.isEmpty()?new ArrayList<>():plan();
  if(canvas==7)adaptive=Board.adaptive(this);
  plans.clear();seed++;
  for(int k=0;k<3;k++)plans.add(make(new Random(seed*113L+k*751L),keep?prior:new ArrayList<>()));
 }
 ArrayList<Cell> make(Random rand,ArrayList<Cell> prior){
  ArrayList<Cell> cells=new ArrayList<>();int n=photos.size();if(n==0)return cells;
  ArrayList<Zone> zones=zones();zones.removeIf(z->layout==0?z.inner:layout<4&&!z.inner);
  int count=repeat?Math.max(72,n):n;
  ArrayList<Integer> pool=new ArrayList<>();for(int i=0;i<n;i++)pool.add(i);
  while(pool.size()<count){ArrayList<Integer> next=new ArrayList<>();for(int i=0;i<n;i++)next.add(i);Collections.shuffle(next,rand);pool.addAll(next.subList(0,Math.min(n,count-pool.size())));}
  boolean frozen=prior.size()==count&&prior.stream().anyMatch(c->c.lock);
  if(!frozen&&page())return Board.mosaic(this,pool,rand);
  double factor=Board.presets[0]/bodyRatio();
  boolean custom=mode==14||layout==4;
  if(frozen){for(Cell c:prior){Cell d=c.copy();if(d.lock)pool.remove((Integer)d.id);else{d.scale=1;d.fx=d.fy=.5f;d.id=-1;}cells.add(d);}}
  else{
   double aspect=0;for(Photo p:photos)aspect+=Math.log(p.r);aspect=Math.exp(aspect/n);
   int[] need=new int[5];if(custom)for(int i:pool)need[photos.get(i).group]++;
   if(layout==0&&pattern==2&&count>=3){
    Zone strip=Collections.max(zones,Comparator.comparingDouble(z->z.width()*z.height()));
    float split=strip.left+strip.width()*.56f;
    zones.add(new Zone(split,strip.top,strip.right,strip.bottom,false));strip.right=split;
   }
   double[] weights=new double[zones.size()];
   for(int j=0;j<zones.size();j++){Zone z=zones.get(j);weights[j]=z.width()*z.height()*(z.width()==W?1:z.width()<360?2.3:1.46)*(.94+rand.nextDouble()*.12);}
   for(int i=0;i<count;i++){
    int wanted=0;for(Zone z:zones)if(need[z.group()]>0){wanted=z.group();break;}
    double best=-1;Zone target=null;
    for(int j=0;j<zones.size();j++){
     Zone z=zones.get(j);if(wanted!=0&&z.group()!=wanted)continue;
     double score=weights[j]/(z.count+.48);
     if(z.count==0&&(count>=zones.size()||z.width()==W))score+=1e9;
     if(layout==0&&pattern==2&&z.width()==W*.56f)score=z.count==0?2e9:0;
     if(mode==13&&z.width()==2650&&z.count>0)score=0;
     if(score>best){best=score;target=z;}
    }target.count++;if(wanted!=0)need[wanted]--;
   }
   for(Zone z:zones){
    int k=z.count;if(k==0)continue;
    int rows=Math.max(1,Math.min(k,(int)Math.round(Math.sqrt(k*aspect*factor*z.height()/z.width())+.18*(rand.nextDouble()-.5))));
    for(int j=0;j<rows;j++){
     int cols=(j+1)*k/rows-j*k/rows;
     for(int i=0;i<cols;i++)cells.add(new Cell(new RectF(z.left+z.width()*i/cols,z.top+z.height()*j/rows,z.left+z.width()*(i+1)/cols,z.top+z.height()*(j+1)/rows),-1,z.inner));
    }
   }
  }
  Collections.shuffle(pool,rand);
  ArrayList<Cell> order=new ArrayList<>();for(Cell c:cells)if(!c.lock)order.add(c);
  if(custom){
   for(Iterator<Integer> it=pool.iterator();it.hasNext();){
    int id=it.next(),g=photos.get(id).group;if(g==0)continue;
    Cell target=null;double best=1e6;
    for(Cell c:order)if((c.inside?4:c.box.bottom<=Y?1:c.box.top>=B?3:2)==g){
     double diff=Math.abs(Math.log(photos.get(id).r*factor*c.box.height()/c.box.width()))+rand.nextDouble()*.1;
     if(diff<best){target=c;best=diff;}
    }
    if(target!=null){target.id=id;order.remove(target);it.remove();}
   }
  }
  boolean sorted=mode>0&&mode!=5&&mode<13;
  if(sorted){pool.sort(Comparator.comparingDouble(i->key(photos.get(i))));order.sort(Comparator.comparingDouble(this::location));}
  else{Collections.shuffle(order,rand);order.sort(Comparator.comparingDouble(c->-Math.abs(Math.log(c.box.width()/c.box.height()))));}
  ArrayList<Cell> placed=new ArrayList<>();
  for(Cell c:order){
   double best=Double.MAX_VALUE;int pick=0;
   int lim=sorted?Math.min(pool.size(),mode>=6&&mode<=9?1:Math.max(2,count/12)):pool.size();
   ArrayList<Cell> near=new ArrayList<>();
   if(mode==0||repeat)for(Cell a:placed)if(Math.abs(c.box.centerX()-a.box.centerX())<920&&Math.abs(c.box.centerY()-a.box.centerY())<720)near.add(a);
   for(int i=0;i<lim;i++){
    Photo p=photos.get(pool.get(i));double cost=Math.abs(Math.log(p.r*factor*c.box.height()/c.box.width()))+rand.nextDouble()*(mode==5?.7:.18)+(sorted?4.*i/count:0);
    for(Cell a:near){Photo other=photos.get(a.id);if(other==p)cost+=8;if(mode==0)cost+=.3*Math.exp(-(Math.abs(other.heat-p.heat)+Math.abs(other.light-p.light))/45);}
    if(cost<best){best=cost;pick=i;}
   }
   c.id=pool.remove(pick);placed.add(c);
  }
  if(!frozen&&layout==0&&pattern==2){
   Cell big=Collections.max(cells,Comparator.comparingDouble(c->c.box.width()*c.box.height()));
   for(Cell c:cells)if(photos.get(c.id).uri.equals(hero)){int tmp=c.id;c.id=big.id;big.id=tmp;break;}
  }
  if(!frozen&&!(layout==0&&pattern==1))for(Zone z:zones){
   ArrayList<ArrayList<Cell>> rows=new ArrayList<>();
   for(Cell c:cells)if(z.contains(c.box.centerX(),c.box.centerY())){
    if(rows.isEmpty()||rows.get(rows.size()-1).get(0).box.top!=c.box.top)rows.add(new ArrayList<>());
    rows.get(rows.size()-1).add(c);
   }
   double total=0;double[] depths=new double[rows.size()];
   for(int j=0;j<rows.size();j++){double sum=0;for(Cell c:rows.get(j))sum+=ratio(c);total+=depths[j]=z.width()/sum;}
   float y=z.top;
   for(int j=0;j<rows.size();j++){
    float bottom=j==rows.size()-1?z.bottom:y+(float)(z.height()*depths[j]/total),x=z.left;
    for(Cell c:rows.get(j)){float end=Math.min(z.right,x+(float)(ratio(c)*depths[j]));c.box.set(x,y,end,bottom);x=end;}
    y=bottom;
   }
  }
  return cells;
 }
 double ratio(Cell c){return Math.min(4,Math.max(.28,photos.get(c.id).r));}
 ColorFilter filter(boolean gray){
  if(!gray&&tone==0)return null;
  ColorMatrix cm=new ColorMatrix();float k=power/100f;
  float[] sat={1,.75f,.72f,.68f,0,.2f,.5f};
  cm.setSaturation(gray?0:1+k*(sat[tone]-1));
  if(!gray){
   float[][] coef={{1,0,0,0},{1.15f,-14,-4,6},{.88f,37,42,40},{.9f,38,25,8},{1.12f,5,0,-9},{1,0,0,0},{.96f,-7,10,29}};
   float[] a=coef[tone];float gain=1+k*(a[0]-1);
   cm.postConcat(new ColorMatrix(new float[]{gain,0,0,0,k*a[1],0,gain-(tone==4?.21f*k:0),0,0,k*a[2],0,0,gain-(tone==4?.55f*k:0),0,k*a[3],0,0,0,1,0}));
  }return new ColorMatrixColorFilter(cm);
 }
 Shader grad(int w,int h,boolean full,int[] cols){
  float x=full?0:w*margin()/(float)W,y=full?0:h*Y/(float)H;
  return new LinearGradient(x,y,horizontal?w-x:x,horizontal?y:h-y,cols,null,Shader.TileMode.CLAMP);
 }
 void paintPhoto(Canvas canvas,Cell c,RectF rect,boolean full)throws Exception{
  Photo p=photos.get(c.id);float w=rect.width(),h=rect.height();if(w<1||h<1)return;
  float q=Math.max(p.r*(1-stretch/100f),Math.min(p.r*(1+stretch/100f),w/h));
  if(p.r>1)q=Math.max(1,q);if(p.r<1)q=Math.min(1,q);
  float tw=Math.min(w,h*q)*c.scale,th=Math.min(h,w/q)*c.scale;
  float x=rect.left+(w-tw)*c.fx,y=rect.top+(h-th)*c.fy;
  int size=Math.max(1,Math.round(Math.max(tw,th)*1.25f));
  Bitmap im=full&&size>288?decode(p,size,false):p.thumb;
  Paint paint=new Paint(Paint.FILTER_BITMAP_FLAG);paint.setColorFilter(filter(layout==5&&!c.inside));
  canvas.save();canvas.clipRect(rect);
  if(extend&&(tw<w-.3||th<h-.3)){
   Bitmap small=Bitmap.createScaledBitmap(im,Math.min(12,im.getWidth()),Math.min(12,im.getHeight()),true);
   BitmapShader sh=new BitmapShader(small,Shader.TileMode.CLAMP,Shader.TileMode.CLAMP);
   Matrix mat=new Matrix();mat.setScale(tw/small.getWidth(),th/small.getHeight());mat.postTranslate(x,y);sh.setLocalMatrix(mat);
   paint.setShader(sh);canvas.drawRect(rect,paint);paint.setShader(null);if(small!=im)small.recycle();
  }
  canvas.drawBitmap(im,null,new RectF(x,y,x+tw,y+th),paint);canvas.restore();
  if(full&&im!=p.thumb)im.recycle();
 }
 RectF rect(Cell c,int w,int h){
  RectF r=c.box;RectF box=new RectF(Math.round(r.left*w/W),Math.round(r.top*h/H),Math.round(r.right*w/W),Math.round(r.bottom*h/H));
  float d=Math.max(0,Math.min(gap*w/(float)W,Math.min(box.width(),box.height())-1)/2);
  box.inset(d,d);return box;
 }
 Path digits(int w,int h){
  if(overlay()&&type.custom())return type.titlePath(this,w,h);
  Path path=new Path();
  for(Zone z:zones())if(z.inner){Path bit=new Path();bit.addRect(z.left*w/W,z.top*h/H,z.right*w/W,z.bottom*h/H,Path.Direction.CW);path.op(bit,Path.Op.UNION);}
  return path;
 }
 Bitmap render(int index,int w,boolean full)throws Exception{return render(index,w,full,false);}
 Bitmap render(int index,int w,boolean full,boolean hide)throws Exception{
  int h=bodyHeight(w),height=h+(footer?Math.round(w*.069f):0);
  Bitmap out=Bitmap.createBitmap(w,height,Bitmap.Config.ARGB_8888);Canvas cv=new Canvas(out);
  Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
  List<Cell> cells=plans.get(index);boolean empty=cells.isEmpty();
  cv.drawColor(empty?0xff292f39:bg);
  if(!empty&&layout==2){p.setShader(grad(w,h,true,colors));cv.drawRect(0,0,w,h,p);p.setShader(null);}
  if(!empty&&layout==3){
   Photo ph=coverPhoto();
   Bitmap im=full?decode(ph,w,false):ph.thumb;
   float s=Math.max((float)w/im.getWidth(),(float)h/im.getHeight()),dx=(w-s*im.getWidth())/2,dy=(h-s*im.getHeight())/2;
   cv.drawBitmap(im,null,new RectF(dx,dy,w-dx,h-dy),p);cv.drawColor(0x88000000);if(full)im.recycle();
  }
  if(!empty&&extend&&(layout==0||layout>=4)&&(cells.size()<zones().size()+6||mode==14||layout==4)&&gap==0){
   p.setShader(grad(w,h,true,palette(1)));cv.drawRect(0,0,w,h,p);p.setShader(null);cv.drawColor(0x77000000);
  }
  Path path=digits(w,h);
  if(!empty&&layout!=0&&layout<6){
   p.setShader(grad(w,h,false,palette(0)));cv.drawPath(path,p);p.setShader(null);
  }
  for(Cell c:cells)paintPhoto(cv,c,rect(c,w,h),full);
  if(layout!=7){
   if(!hide||!overlay())drawYear(cv,out,path,w,h,empty);
   if(!hide)type.drawSign(cv,path,w,h);
  }
  if(footer){
   p.setStyle(Paint.Style.FILL);p.setColor(0xff161b24);cv.drawRect(0,h,w,height,p);
   p.setColor(Color.WHITE);p.setTextSize(w*.021f);p.setFakeBoldText(true);
   String title=caption.isEmpty()?year+"   /   MY YEAR IN PHOTOS":caption;
   if(p.measureText(title)>w*.44f)p.setTextSize(p.getTextSize()*w*.44f/p.measureText(title));
   cv.drawText(title,w*.025f,h+w*.042f,p);p.setFakeBoldText(false);p.setTextSize(w*.016f);p.setColor(0xffdbe0e8);
   cv.drawText(photos.size()+" PHOTOS   ·   "+period(),w*.49f,h+w*.041f,p);
   int i=0;for(int c:palette(0)){p.setColor(c);cv.drawCircle(w*(.916f+i++*.023f),h+w*.035f,w*.009f,p);}
  }
  return out;
 }
 void annotations(Canvas cv,Bitmap out,Path path,int w,int h){
  if(layout==7)return;
  if(overlay())drawYear(cv,out,path,w,h,false);
  type.drawSign(cv,path,w,h);
 }
 void drawYear(Canvas cv,Bitmap out,Path path,int w,int h,boolean empty){
  int height=out.getHeight();Paint p=new Paint(3);
  RectF area=Typography.bounds(path);
  if(area.isEmpty())return;
  boolean blend=type.opacity<100&&(empty||layout==0||layout==6);
  if(blend){
   if(type.opacity==0)return;
   float pad=w*.05f;
   cv.saveLayerAlpha(area.left-pad,area.top-pad,area.right+pad,area.bottom+pad,Math.round(type.opacity*2.55f));
  }
  if(layout==0||layout==6||empty){
   if(stroke>0){
    p.setColor(ink);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(2*Math.max(1,w*stroke/1000f));
    cv.drawPath(path,p);p.setStyle(Paint.Style.FILL);
   }
   int[] cols=colors;
   if(style>=3&&style<=5){
    int[] pair={0xff465269,0xff986328,0xff995951};int[] high={0xffdae4ef,0xfff8cf77,0xffffb7a5};
    int d=pair[style-3],l=high[style-3];cols=new int[]{d,l,Color.WHITE,l,d,l,Color.WHITE,l};
   }
   if(style==10){cols=new int[]{colors[0],colors[1],colors[2],colors[1],colors[0]};}
   if(style==11)p.setColor(solid);else p.setShader(new LinearGradient(area.left,area.top,horizontal?area.right:area.left,horizontal?area.top:area.bottom,cols,null,Shader.TileMode.CLAMP));
   if(style==6||style==7)p.setShadowLayer(w/110f,style==7?w/200f:0,style==7?w/150f:0,style==7?0xff000000:colors[1]);
   if(style==1||style==2||style==9){
    cv.save();cv.clipPath(path);
    Bitmap tiny=Bitmap.createScaledBitmap(out,32,18,true);cv.drawBitmap(tiny,null,new RectF(0,0,w,height),new Paint(2));tiny.recycle();cv.restore();
    p.setAlpha(style==1?176:style==2?126:55);
   }
   cv.drawPath(path,p);p.setShader(null);p.clearShadowLayer();p.setAlpha(255);
   if(style==8){Random rnd=new Random(26);cv.save();cv.clipPath(path);p.setStrokeWidth(Math.max(1,w/1400f));for(int j=0;j<62000;j++){p.setColor(j%2==0?0x44ffffff:0x44000000);cv.drawPoint(area.left+area.width()*rnd.nextFloat(),area.top+area.height()*rnd.nextFloat(),p);}cv.restore();}
   if(style==2){cv.save();cv.clipPath(path);p.setShader(new LinearGradient(0,h*.3f,w*.14f,h*.68f,new int[]{0x88ffffff,0x00777777,0x77ffffff,0x201b3954},null,Shader.TileMode.MIRROR));cv.drawPath(path,p);p.setShader(null);cv.restore();}
   if(style==6){p.setColor(0xdd0a0f21);cv.drawPath(path,p);}
   if(style==1||style==2||style==6||style==7||style==9){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(w/(style==6?350f:660f));p.setColor(0xdbffffff);cv.drawPath(path,p);}
  }else if(layout!=7){
   if(layout>=4){cv.save();cv.clipOutPath(path);cv.drawColor(layout==4?0x79061020:0x30000910);cv.restore();}
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(Math.max(1,w/550f));p.setColor(0xcbffffff);cv.drawPath(path,p);
  }
  if(blend)cv.restore();
 }
 String period(){
  long start=Long.MAX_VALUE,end=0;for(Photo p:photos)if(p.date>0){start=Math.min(start,p.date);end=Math.max(end,p.date);}
  SimpleDateFormat f=new SimpleDateFormat("yyyy.MM.dd",Locale.US);
  return end==0?String.valueOf(year):f.format(new Date(start))+" – "+f.format(new Date(end));
 }
 JSONObject save()throws Exception{
  JSONObject o=new JSONObject();o.put("settings",new JSONArray(new int[]{year,layout,mode,style,tone,power,stretch,gap,bg,choice,seed}));
  o.put("typography",type.save());
  o.put("embedded",true);o.put("board",new JSONArray(new int[]{canvas,cw,ch,pattern,lines,size,dx,dy,stroke,ink,solid}));
  o.put("hero",hero);o.put("follow",follow);o.put("adaptive",adaptive);
  o.put("sides",sides);o.put("shuffleReveal",shuffleReveal);
  o.put("colors",new JSONArray(colors));o.put("caption",caption);o.put("cover",cover);o.put("horizontal",horizontal);o.put("footer",footer);o.put("repeat",repeat);o.put("extend",extend);
  JSONArray ps=new JSONArray(),all=new JSONArray();
  for(Photo p:photos)ps.put(new JSONArray().put(p.uri).put(p.group));
  for(List<Cell> plan:plans){JSONArray cs=new JSONArray();for(Cell c:plan)cs.put(new JSONArray().put(c.id).put(c.box.left).put(c.box.top).put(c.box.right).put(c.box.bottom).put(c.inside).put(c.lock).put(c.scale).put(c.fx).put(c.fy));all.put(cs);}
  return o.put("photos",ps).put("plans",all);
 }
 static Wall load(ContentResolver cr,JSONObject o,Map<String,Photo> cache)throws Exception{
  Wall w=new Wall(cr);JSONArray a=o.getJSONArray("settings");
  w.type.load(cr,o.optJSONObject("typography"));
  JSONArray b=o.optJSONArray("board");
  if(b==null){w.canvas=0;w.follow=false;}
  else{
   w.canvas=b.getInt(0);w.cw=b.getInt(1);w.ch=b.getInt(2);w.pattern=b.getInt(3);w.lines=b.getInt(4);
   w.size=b.getInt(5);w.dx=b.getInt(6);w.dy=b.getInt(7);w.stroke=b.getInt(8);w.ink=b.getInt(9);w.solid=b.getInt(10);
   w.hero=o.optString("hero");w.follow=o.optBoolean("follow",true);w.adaptive=(float)o.getDouble("adaptive");
   if(w.canvas<0||w.canvas>7||w.cw<1||w.ch<1||!(w.aspect()>=.25&&w.aspect()<=4)||w.pattern<0||w.pattern>2||w.lines<0||w.lines>2||w.size<15||w.size>150||w.dx< -100||w.dx>100||w.dy< -100||w.dy>100||w.stroke<0||w.stroke>12)throw new IOException("无效画布");
  }
  w.sides=o.optInt("sides",4);w.shuffleReveal=o.optBoolean("shuffleReveal",true);
  if(w.sides<2||w.sides>12)throw new IOException("无效间距");
  w.year=a.getInt(0);w.layout=a.getInt(1);w.mode=a.getInt(2);w.style=a.getInt(3);w.tone=a.getInt(4);w.power=a.getInt(5);w.stretch=a.getInt(6);w.gap=a.getInt(7);w.bg=a.getInt(8);w.choice=a.getInt(9);w.seed=a.getInt(10);
  if(w.gap<0||w.gap>80||w.power<0||w.power>100||w.year<1000||w.year>9999||w.mode<0||w.mode>=MODES.length||w.layout<0||w.layout>=POS.length||w.style<0||w.style>=LOOK.length||w.tone<0||w.tone>=TONES.length||w.choice<0||w.choice>2||w.stretch<0||w.stretch>20)throw new IOException("无效工程");
  for(int i=0;i<3;i++)w.colors[i]=o.getJSONArray("colors").getInt(i);
  w.caption=o.optString("caption");w.cover=o.optString("cover");w.horizontal=o.optBoolean("horizontal");w.footer=o.optBoolean("footer");w.repeat=o.optBoolean("repeat");w.extend=o.optBoolean("extend");
  JSONArray ps=o.getJSONArray("photos");
  if(ps.length()>300)throw new IOException("最多支持 300 张照片");
  for(int i=0;i<ps.length();i++){
   JSONArray item=ps.getJSONArray(i);String uri=item.getString(0);if(!uri.startsWith("content://"))throw new IOException("无效照片路径");
   Photo p=cache.get(uri);if(p==null)p=w.read(uri);p.group=item.getInt(1);if(p.group<0||p.group>4)p.group=0;w.photos.add(p);
  }
  JSONArray all=o.getJSONArray("plans");for(int j=0;j<3;j++){ArrayList<Cell> cs=new ArrayList<>();JSONArray list=all.getJSONArray(j);
   if(list.length()>300||list.length()<ps.length())throw new IOException("无效方案");
   for(int k=0;k<list.length();k++){
    JSONArray d=list.getJSONArray(k);Cell c=new Cell(new RectF((float)d.getDouble(1),(float)d.getDouble(2),(float)d.getDouble(3),(float)d.getDouble(4)),d.getInt(0),d.getBoolean(5));
    if(c.id<0||c.id>=w.photos.size()||c.box.isEmpty()||c.box.left<0||c.box.top<0||c.box.right>W+1||c.box.bottom>H+1)throw new IOException("无效排版");
    c.lock=d.getBoolean(6);c.scale=(float)d.getDouble(7);c.fx=(float)d.getDouble(8);c.fy=(float)d.getDouble(9);if(c.scale<.5f||c.scale>1||c.fx<0||c.fx>1||c.fy<0||c.fy>1)throw new IOException("无效位置");cs.add(c);
   }w.plans.add(cs);
  }
  if(w.layout==3&&!w.cover.isEmpty()&&w.photos.stream().noneMatch(p->p.uri.equals(w.cover))&&w.cover.startsWith("content://")){
   try{w.background=cache.get(w.cover);if(w.background==null)w.background=w.read(w.cover);}catch(Exception unavailable){w.cover="";}
  }
  // Rebuild only old layouts whose photo boxes cross a glyph. Keep edits and locks.
  if(!o.has("embedded")&&w.layout==0){
   for(int j=0;j<w.plans.size();j++){
    ArrayList<Cell> old=w.plans.get(j);
    boolean crosses=false;
    for(Zone z:w.zones())if(z.inner)for(Cell c:old){
     RectF overlap=new RectF(c.box);
     if(overlap.intersect(z)&&overlap.width()>.05f&&overlap.height()>.05f)crosses=true;
    }
    if(crosses){
     ArrayList<Cell> fresh=w.make(new Random(w.seed*113L+j*751L),new ArrayList<>());
     if(fresh.size()==old.size())for(int i=0;i<old.size();i++)old.get(i).box=fresh.get(i).box;
     else w.plans.set(j,fresh);
    }
   }
  }
  // Legacy sevens had photos across the stem. Re-tile once on import.
  if(!o.has("sides")&&String.valueOf(w.year).contains("7"))w.generate(false);
  return w;
 }
}
