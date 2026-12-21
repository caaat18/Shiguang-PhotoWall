package cn.shiguang.photowall;

import android.content.ContentResolver;
import android.graphics.*;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import java.io.*;
import org.json.*;

// Text is stored separately from the numeric poster template. Only a full-page
// layout substitutes a system font or a custom string for the classic digits.
final class Typography {
 static final String[] FACES={"模板数字","系统黑体","系统衬线","等宽","细体","粗体","导入字体…","马善政书法","站酷快乐","龙藏手写"};
 static final String[] FILLS={"纯色","左右渐变","上下渐变"};
 boolean signEnabled=false;
 int topMargin=-1;
 int opacity=100,verticalMargin=-1,titleFont,signFont=1,signSize=5,signX,signY,signOpacity=100,signFill;
 int signColor=Color.WHITE,signEnd=0xff8ce6c2;
 String title="",signature="",titleUri="",signUri="";
 Typeface titleFace,signFace;

 static Typeface readFace(ContentResolver cr,String name)throws IOException{
  if(!name.startsWith("content://"))throw new IOException("请选择字体文件");
  try(ParcelFileDescriptor fd=cr.openFileDescriptor(Uri.parse(name),"r")){
   if(fd!=null){
    Typeface t=new Typeface.Builder(fd.getFileDescriptor()).build();
    if(t!=null)return t;
   }
  }
  throw new IOException("无法打开字体，请选择 TTF 或 OTF");
 }
 // Font 0 uniquely selects the numeric template, including after project load.
 void setTitle(String value){
  title=value;
  if(titleFont==0&&!title.isEmpty())setFace(false,1,"",null);
 }
 void setFace(boolean sign,int n,String uri,Typeface face){
  if(sign){signFont=n;signFace=face;signUri=uri;}
  else{if(n==0)title="";titleFont=n;titleFace=face;titleUri=uri;}
 }
 static final Typeface[] bundled=new Typeface[3];
 static synchronized Typeface bundled(int id){
  if(bundled[id]==null&&Wall.assets!=null){
   bundled[id]=Typeface.createFromAsset(Wall.assets,new String[]{"brush","happy","pen"}[id]+".ttf");
  }
  return bundled[id]!=null?bundled[id]:Typeface.DEFAULT;
 }
 Typeface face(boolean sign){
  switch(sign?signFont:titleFont){
   case 1:return Typeface.SANS_SERIF;
   case 2:return Typeface.SERIF;
   case 3:return Typeface.MONOSPACE;
   case 4:return Typeface.create("sans-serif-light",0);
   case 5:return Typeface.DEFAULT_BOLD;
   case 7:case 8:case 9:return bundled((sign?signFont:titleFont)-7);
   case 6:Typeface f=sign?signFace:titleFace;if(f!=null)return f;
  }
  return Typeface.DEFAULT_BOLD;
 }
 boolean custom(){return titleFont!=0;}
 boolean missingFont(){return (titleFont==6&&titleFace==null)||(signFont==6&&signFace==null);}
 String label(boolean sign){
  int n=sign?signFont:titleFont;
  return n==6?((sign?signFace:titleFace)==null?"请重新选字体":"本地字体"):FACES[n];
 }
 JSONObject save()throws JSONException{
  return new JSONObject().put("topMargin",topMargin).put("signEnabled",signEnabled).put("title",title).put("signature",signature).put("opacity",opacity)
   .put("verticalMargin",verticalMargin).put("titleFont",titleFont).put("signFont",signFont)
   .put("titleUri",titleUri).put("signUri",signUri).put("signX",signX).put("signY",signY)
   .put("signOpacity",signOpacity).put("signFill",signFill).put("signColor",signColor)
   .put("signEnd",signEnd).put("signSize",signSize);
 }
 void load(ContentResolver cr,JSONObject o)throws Exception{
  if(o==null)return;
  title=o.optString("title","");signature=o.optString("signature","");
  signEnabled=o.optBoolean("signEnabled",!signature.isEmpty());topMargin=o.optInt("topMargin",-1);
  opacity=o.optInt("opacity",100);verticalMargin=o.optInt("verticalMargin",-1);
  titleFont=o.optInt("titleFont",0);signFont=o.optInt("signFont",1);
  titleUri=o.optString("titleUri","");signUri=o.optString("signUri","");
  signX=o.optInt("signX");signY=o.optInt("signY");signFill=o.optInt("signFill");
  signOpacity=o.optInt("signOpacity",100);signSize=o.optInt("signSize",5);
  signColor=o.optInt("signColor",Color.WHITE);signEnd=o.optInt("signEnd",0xff8ce6c2);
  if(title.length()>80||signature.length()>80||opacity<0||opacity>100||verticalMargin< -1||verticalMargin>47||
     titleFont<0||titleFont>9||signFont<1||signFont>9||topMargin< -1||topMargin>47||signX< -100||signX>100||signY< -100||signY>100||
     signFill<0||signFill>2||signOpacity<0||signOpacity>100||signSize<1||signSize>40)
   throw new IOException("无效文字设置");
  setTitle(title); // 2.1.0 allowed a custom title with the template font selected.
  try{if(titleFont==6)titleFace=readFace(cr,titleUri);}catch(Exception ignored){}
  try{if(signFont==6)signFace=readFace(cr,signUri);}catch(Exception ignored){}
 }
 static float bound(float v,float a,float b){return Math.max(a,Math.min(b,v));}
 static RectF bounds(Path p){RectF r=new RectF();p.computeBounds(r,true);return r;}
 Path titlePath(Wall wall,int w,int h){
  String s=title.isEmpty()?String.valueOf(wall.year):title;
  Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.SUBPIXEL_TEXT_FLAG);
  p.setTypeface(face(false));p.setTextSize(156);p.setTextAlign(Paint.Align.CENTER);
  Path src=new Path();
  int count=s.codePointCount(0,s.length()),step=wall.lines==0?count:wall.lines==1?(count+1)/2:1;
  for(int i=0,row=0;i<count;i+=step,row++){
   int a=s.offsetByCodePoints(0,i),b=s.offsetByCodePoints(0,Math.min(count,i+step));
   Path part=new Path();p.getTextPath(s,a,b,0,row*188,part);src.addPath(part);
  }
  RectF r=bounds(src);if(r.isEmpty())return src;
  boolean manual=wall.lines>0&&verticalMargin>=0;
  float wide=w*(1-.02f*(manual?verticalMargin:wall.sides));
  float width=Math.min(w,wide*(manual?1:wall.size*.01f));
  float height=h*Math.min(.96f,(wall.lines>0?.84f:.5f)*wall.size*.01f);
  float natural=Math.min(width/r.width(),height/r.height());
  float sx=manual?width/r.width():natural;
  float scale=wall.lines>0&&topMargin>=0?h*(1-.02f*topMargin)/r.height():natural;
  float x=(w-r.width()*sx)*(.5f+wall.dx/200f);
  float y=(h-r.height()*scale)*(.5f+wall.dy/200f);
  Matrix m=new Matrix();m.setScale(sx,scale);m.postTranslate(x-r.left*sx,y-r.top*scale);src.transform(m);
  return src;
 }
 void drawSign(Canvas cv,Path path,int w,int h){
  if(!signEnabled||signature.isEmpty()||signOpacity==0)return;
  Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.SUBPIXEL_TEXT_FLAG);
  p.setTypeface(face(true));p.setTextSize(Math.min(w,h)*signSize*.01f);
  float needed=p.measureText(signature);
  if(needed>w*.96f)p.setTextSize(p.getTextSize()*w*.96f/needed);
  float width=p.measureText(signature);
  RectF r=bounds(path);
  Paint.FontMetrics fm=p.getFontMetrics();float height=fm.descent-fm.ascent;
  float x=bound(r.centerX()-width/2+signX*w*.01f,0,w-width);
  float y=bound(r.bottom+Math.min(w,h)*.016f+h*signY*.01f,0,h-height);
  p.setColor(signColor);
  if(signFill!=0)p.setShader(new LinearGradient(x,y,signFill==1?x+Math.max(width,1):x,
    signFill==1?y:y+height,signColor,signEnd,Shader.TileMode.CLAMP));
  p.setAlpha(Math.round(signOpacity*2.55f));
  cv.drawText(signature,x,y-fm.ascent,p);
 }
}


