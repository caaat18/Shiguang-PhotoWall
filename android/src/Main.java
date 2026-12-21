package cn.shiguang.photowall;
import android.app.*;
import android.os.*;
import android.view.*;
import android.view.View.*;
import android.widget.*;
import android.content.*;
import android.content.res.*;
import android.database.Cursor;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.provider.*;
import android.text.*;
import android.util.AtomicFile;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;
import static cn.shiguang.photowall.Wall.*;

public class Main extends Activity {
 Wall wall; LinearLayout root,options,bar,nav; ScrollView sc; Stage stage;
 TextView status; int tab=0,selected=-1,back,panel,ink,muted,card,accent;boolean light,busy;
 int width=3840,quality=95,duration=8,animation=0,videoWidth=1280;boolean png=true,batch,portrait;
 String music=""; int replacement=-1;
 final ExecutorService executor=Executors.newSingleThreadExecutor();
 final Deque<String> past=new ArrayDeque<>(),future=new ArrayDeque<>();
 ProgressDialog progress;
 AtomicFile auto; SharedPreferences prefs;
 static final String[] tabs={"排版","样式","年度","动画","文字"};
 static final String[] areas={"自动","上方","数字之间","下方","数字内部"};
 static final String[] effects={"照片汇聚","时间回溯","数字揭晓","镜头拉远","多米诺翻转","色彩点亮","音乐卡点","年份跨越","渐显","飞入","翻转","缩放","波浪","旋入"};
 int dp(float n){return Math.round(n*getResources().getDisplayMetrics().density);}
 public void onCreate(Bundle state){
  super.onCreate(state);Wall.assets=getAssets();prefs=getSharedPreferences("prefs",0);light=prefs.getBoolean("light",false);
  animation=prefs.getInt("animation",0);videoWidth=prefs.getInt("videoWidth",1280);duration=prefs.getInt("duration",8);portrait=prefs.getBoolean("portrait",false);
  wall=new Wall(getContentResolver());wall.generate(false);
  auto=new AtomicFile(new File(getFilesDir(),"last.json"));
  build();refresh(false);
  if(auto.getBaseFile().exists())run("恢复照片墙",()->{
   try(InputStream in=auto.openRead()){wall=Wall.load(getContentResolver(),readJson(in),new HashMap<>());}
  },()->refreshLoaded(false));
 }
 public void onConfigurationChanged(Configuration c){super.onConfigurationChanged(c);build();refresh(false);}
 public void onPause(){
  super.onPause();
  prefs.edit().putInt("animation",animation).putInt("videoWidth",videoWidth).putInt("duration",duration).putBoolean("portrait",portrait).apply();
 }
 public void onDestroy(){executor.shutdown();if(progress!=null)progress.dismiss();super.onDestroy();}
 public void onBackPressed(){if(busy)return;if(selected!=-1){select(-1);return;}if(stage.zoom>1){stage.reset();return;}super.onBackPressed();}
 void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
 LinearLayout line(boolean horiz){
  LinearLayout v=new LinearLayout(this);v.setOrientation(horiz?0:1);v.setGravity(Gravity.CENTER_VERTICAL);return v;
 }
 LinearLayout.LayoutParams lp(int w,int h,float f){return new LinearLayout.LayoutParams(w,h,f);}
 GradientDrawable shape(int color,float radius){
  GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(radius));return g;
 }
 TextView text(String s,int size,int color,boolean bold){
  TextView t=new TextView(this);t.setText(s);t.setTextColor(color);t.setTextSize(size);t.setGravity(Gravity.CENTER_VERTICAL);
  if(bold)t.setTypeface(Typeface.DEFAULT_BOLD);
  t.setMaxLines(1);t.setEllipsize(TextUtils.TruncateAt.END);return t;
 }
 TextView btn(String s,boolean active,Runnable fn){
  TextView t=text(s,14,active?0xff14372f:ink,true);t.setGravity(Gravity.CENTER);t.setPadding(dp(6),0,dp(6),0);
  t.setBackground(new RippleDrawable(ColorStateList.valueOf(0x3549cda2),shape(active?accent:card,11),null));
  t.setOnClickListener(v->{if(!busy)fn.run();});t.setMinHeight(dp(39));return t;
 }
 void add(LinearLayout row,View t,int width,int height,float weight,int margin){
  LinearLayout.LayoutParams p=lp(width,height,weight);p.setMargins(dp(margin),dp(3),dp(margin),dp(3));row.addView(t,p);
 }
 void button(LinearLayout row,String s,boolean active,Runnable fn){add(row,btn(s,active,fn),0,dp(43),1,3);}
 void build(){
  back=light?0xffeff2f4:0xff101317;panel=light?Color.WHITE:0xff1b1f25;
  ink=light?0xff19222b:0xfff3f5f7;muted=light?0xff576774:0xffa9b3c0;card=light?0xffeef2f4:0xff292f38;accent=0xff9de9cb;
  setTheme(light?android.R.style.Theme_Material_Light_NoActionBar:android.R.style.Theme_Material_NoActionBar);
  getWindow().setStatusBarColor(back);getWindow().setNavigationBarColor(panel);
  root=line(false);root.setBackgroundColor(back);
  root.setOnApplyWindowInsetsListener((v,in)->{
   if(Build.VERSION.SDK_INT>=30){Insets i=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());v.setPadding(i.left,i.top,i.right,i.bottom);}
   else v.setPadding(in.getSystemWindowInsetLeft(),in.getSystemWindowInsetTop(),in.getSystemWindowInsetRight(),in.getSystemWindowInsetBottom());
   return in;});
  getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION|(light?View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR:0));
  LinearLayout header=line(true);header.setPadding(dp(15),0,dp(10),0);root.addView(header,-1,dp(60));
  ImageView logo=new ImageView(this);logo.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));header.addView(logo,dp(32),dp(32));
  TextView title=text("  拾光照片墙",18,ink,true);title.setAutoSizeTextTypeUniformWithConfiguration(11,18,1,android.util.TypedValue.COMPLEX_UNIT_SP);header.addView(title,lp(0,-1,1));
  add(header,btn("＋ 照片",false,()->pick(1)),dp(74),dp(38),0,3);
  add(header,btn("导出",true,this::exportDialog),dp(62),dp(38),0,3);
  add(header,btn("•••",false,this::more),dp(39),dp(38),0,2);
  boolean wide=getResources().getConfiguration().screenWidthDp>=600&&getResources().getConfiguration().orientation==2;
  LinearLayout body=line(wide);root.addView(body,lp(-1,0,1));
  LinearLayout left=line(false);left.setPadding(dp(12),0,dp(12),0);body.addView(left,wide?lp(0,-1,1.25f):lp(-1,0,1.14f));
  stage=new Stage();left.addView(stage,lp(-1,0,1));
  status=text("",12,muted,false);status.setGravity(Gravity.CENTER);left.addView(status,-1,dp(28));status.setOnClickListener(v->stage.reset());
  bar=line(true);left.addView(bar,-1,dp(48));
  LinearLayout right=line(false);right.setPadding(dp(10),dp(6),dp(10),dp(4));body.addView(right,wide?lp(0,-1,1):lp(-1,0,1));
  LinearLayout inner=line(false);inner.setBackground(shape(panel,17));inner.setPadding(dp(8),dp(6),dp(8),dp(4));right.addView(inner,-1,-1);
  nav=line(true);inner.addView(nav,-1,dp(46));
  sc=new ScrollView(this);sc.setVerticalScrollBarEnabled(false);inner.addView(sc,lp(-1,0,1));
  options=line(false);options.setPadding(dp(6),dp(4),dp(6),dp(14));sc.addView(options);
  setContentView(root);
 }
 void controls(){
  options.removeAllViews();nav.removeAllViews();
  if(bar.getChildCount()==0){
  for(int j=0;j<3;j++){
   final int k=j;
   TextView planBtn=btn("方案 "+(j+1),wall.choice==j,()->{wall.choice=k;select(-1);stage.reset();refresh(true);});
   if(!wall.photos.isEmpty())try{
    Bitmap bm=wall.render(j,wall.fitWidth(152),false);BitmapDrawable preview=new BitmapDrawable(getResources(),bm);
    preview.setBounds(0,0,dp(Math.round(24*Math.min(1.7f,wall.outputRatio()))),dp(Math.round(24*Math.min(1,1.7f/wall.outputRatio()))));planBtn.setText(String.valueOf(j+1));planBtn.setContentDescription("方案 "+(j+1));planBtn.setCompoundDrawables(preview,null,null,null);
    planBtn.setPadding(dp(6),0,dp(3),0);
   }catch(Exception|OutOfMemoryError ignored){}
   add(bar,planBtn,0,dp(43),1,3);
  }
  button(bar,"重排",false,()->{remember();wall.generate(true);refresh(true);});
  }
  for(int j=0;j<tabs.length;j++){final int k=j;button(nav,tabs[j],tab==j,()->{tab=k;controls();sc.scrollTo(0,0);});}
  int a=0,b=0,n=wall.photos.size();for(Photo p:wall.photos){if(p.r>1)a++;if(p.r<1)b++;}
  if(tab==0){
   row(n+" 张   ·   横 "+a+"   竖 "+b+"   方 "+(n-a-b),"管理照片",this::library);
   row("画布比例",wall.canvas==6?wall.cw+" ∶ "+wall.ch:Board.formats[wall.canvas],this::chooseCanvas);
   if(wall.layout==0||wall.layout>=6)row("排版",Board.patterns[wall.pattern],()->choose("排版",Board.patterns,wall.pattern,i->change(()->wall.pattern=i,2)));
   row("照片位置",POS[wall.layout],()->choose("照片位置",POS,wall.layout,this::chooseLayout));
   if(wall.layout!=7)spacing();
   row("照片排布",MODES[wall.mode],()->choose("照片排布",MODES,wall.mode,i->change(()->wall.mode=i,i==14?2:1)));
   if(wall.layout==3)row("背景主照片","选择主照片",()->new AlertDialog.Builder(this).setItems(new String[]{"从已导入照片选择","从相册选择"},(d,k)->{if(k==0)library(true);else pick(11);}).show());
   if(wall.layout==4||wall.mode==14)row("长按照片也可指定","管理分区",this::library);
   LinearLayout pair=line(true);options.addView(pair);
   button(pair,(wall.repeat?"✓  ":"")+"允许重复",wall.repeat,()->change(()->wall.repeat=!wall.repeat,2));
   button(pair,(wall.extend?"✓  ":"")+"智能补边",wall.extend,()->change(()->wall.extend=!wall.extend,0));
   slider("拉伸上限",0,20,wall.stretch,"%",i->change(()->wall.stretch=i,0));
   slider("照片间距",0,80,wall.gap," px",i->change(()->wall.gap=i,0));
   colorRow("背景颜色",wall.bg,v->change(()->wall.bg=v,0));
  }else if(tab==4){
   int regen=wall.page()?0:2;
   row("年份",String.valueOf(wall.year),()->input("年份",String.valueOf(wall.year),true,s->{int y=Integer.parseInt(s);if(y<1000||y>9999)throw new IllegalArgumentException();change(()->wall.year=y,regen);}));
   if(wall.layout==7){row("文字已隐藏","显示文字",()->change(()->wall.layout=6,0));return;}
   Typography t=wall.type;
   if(wall.overlay()){
    LinearLayout actions=line(true);options.addView(actions);
    button(actions,"模板数字",!t.custom(),this::useTemplate);
    button(actions,"隐藏文字",false,()->change(()->wall.layout=7,0));
   }
   row("主标题",wall.overlay()&&!t.title.isEmpty()?t.title:"默认年份",()->input("主标题 · 留空使用年份",t.title,false,value->{
    boolean overlay=!value.isEmpty()||t.titleFont!=0;
    change(()->{t.setTitle(value);if(overlay)wall.layout=6;},overlay&&!wall.page()?2:0);
   }));
   row("标题字体",wall.overlay()?t.label(false):Typography.FACES[0],()->font(false));
   if(!wall.overlay())hint("自定义标题或字体会切换至满版叠加");
   row("文字排列",Board.lines[wall.lines],()->choose("文字排列",Board.lines,wall.lines,i->change(()->wall.lines=i,regen)));
   spacing();
   slider("大小",15,150,wall.size,"%",i->change(()->wall.size=i,regen));
   slider("水平位置",-100,100,wall.dx,"%",i->change(()->wall.dx=i,regen));
   slider("垂直位置",-100,100,wall.dy,"%",i->change(()->wall.dy=i,regen));
   if(wall.layout==0||wall.layout==6){
    slider("标题不透明度",0,100,t.opacity,"%",i->change(()->t.opacity=i,0));
    row("标题材质",LOOK[wall.style],()->choose("标题材质",LOOK,wall.style,i->change(()->wall.style=i,0)));
    if(wall.style==11)colorRow("文字颜色",wall.solid,i->change(()->wall.solid=i,0));
    slider("描边",0,12,wall.stroke,"‰",i->change(()->wall.stroke=i,0));
    if(wall.stroke>0)colorRow("描边颜色",wall.ink,i->change(()->wall.ink=i,0));
   }
   row("署名",t.signEnabled?"已开启":"已关闭",()->{
    if(!t.signEnabled&&t.signature.isEmpty())signature();
    else change(()->t.signEnabled=!t.signEnabled,0);
   });
   if(t.signEnabled){
    row("署名文字",t.signature,this::signature);
    row("署名字体",t.label(true),()->font(true));
    slider("署名大小",1,40,t.signSize,"%",i->change(()->t.signSize=i,0));
    slider("署名横移",-100,100,t.signX,"%",i->change(()->t.signX=i,0));
    slider("署名纵移",-100,100,t.signY,"%",i->change(()->t.signY=i,0));
    slider("署名不透明度",0,100,t.signOpacity,"%",i->change(()->t.signOpacity=i,0));
    row("署名填充",Typography.FILLS[t.signFill],()->choose("署名填充",Typography.FILLS,t.signFill,i->change(()->t.signFill=i,0)));
    colorRow(t.signFill==0?"署名颜色":"起始颜色",t.signColor,i->change(()->t.signColor=i,0));
    if(t.signFill!=0)colorRow("结束颜色",t.signEnd,i->change(()->t.signEnd=i,0));
   }
  }else if(tab==1){

   row("渐变方向",wall.horizontal?"从左到右":"从上到下",()->change(()->wall.horizontal=!wall.horizontal,0));
   LinearLayout pal=line(true);options.addView(pal);
   for(int j=0;j<3;j++){final int k=j;TextView t=btn("",false,()->colorPicker(wall.colors[k],v->change(()->wall.colors[k]=v,0)));t.setBackground(shape(wall.colors[k],10));t.setContentDescription("渐变色 "+(k+1));add(pal,t,0,dp(38),1,3);}
   button(pal,"原色",false,()->change(()->wall.colors=DEFAULT.clone(),0));
   if(n>0){hint("照片取色推荐");LinearLayout rec=line(true);options.addView(rec);
    for(int j=0;j<3;j++){int[] colors=wall.palette(j);TextView t=btn("",false,()->change(()->wall.colors=colors.clone(),0));GradientDrawable grad=new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,colors);grad.setCornerRadius(dp(8));t.setBackground(grad);t.setContentDescription("推荐 "+(j+1));add(rec,t,0,dp(34),1,3);}}
   row("统一色调",TONES[wall.tone],()->choose("统一色调",TONES,wall.tone,i->change(()->wall.tone=i,0)));
   slider("调色强度",0,100,wall.power,"%",i->change(()->wall.power=i,0));
  }else if(tab==2){
   row("年份",String.valueOf(wall.year),()->input("年份",String.valueOf(wall.year),true,s->{int y=Integer.parseInt(s);if(y<1000||y>9999)throw new IllegalArgumentException();change(()->wall.year=y,wall.page()?0:2);}));
   row("年度信息栏",wall.footer?"显示":"隐藏",()->change(()->wall.footer=!wall.footer,wall.canvas!=0&&!wall.page()?2:0));
   row("年度标题",wall.caption.isEmpty()?"默认":wall.caption,()->input("年度标题",wall.caption,false,s->change(()->wall.caption=s,0)));
   hint("照片 "+n+" 张    ·    "+wall.period());
   Set<Integer> months=new HashSet<>();for(Photo p:wall.photos)if(p.month>0)months.add(p.month);
   hint("有拍摄记录的月份   "+months.size());hint("常用相机   "+popular(0));hint("常用镜头   "+popular(1));hint("常用焦段   "+popular(2));
   Set<String> cities=new LinkedHashSet<>();for(Photo p:wall.photos)if(!p.city.isEmpty())cities.add(p.city);
   hint(cities.isEmpty()?"城市估算   —":"城市估算   "+cities.size()+"  ·  "+TextUtils.join("、",cities));
   hint("离线城市数据 · GeoNames / CC BY 4.0");
  }else{
   row("动画效果",effects[animation],()->choose("动画效果",effects,animation,i->{animation=i;controls();}));
   if(animation==1)row("出场顺序",wall.shuffleReveal?"随机":"拍摄时间",()->change(()->wall.shuffleReveal=!wall.shuffleReveal,0));
   row("视频规格",videoWidth==3840?"4K":videoWidth==1920?"1080p":"720p",()->choose("清晰度",new String[]{"720p","1080p","4K"},videoWidth==3840?2:videoWidth==1920?1:0,i->{videoWidth=new int[]{1280,1920,3840}[i];controls();}));
   String[] dirs={"跟随画布","横屏 16∶9","竖屏 9∶16"};int dir=wall.follow?0:portrait?2:1;
   row("画面方向",dirs[dir],()->choose("画面方向",dirs,dir,i->change(()->{wall.follow=i==0;portrait=i==2;},0)));
   slider("视频时长",3,30,duration," 秒",i->duration=i);
   row("背景音乐",music.isEmpty()?"选择 M4A":"移除音乐",()->{if(music.isEmpty())pick(5);else{music="";controls();}});
   LinearLayout buttons=line(true);options.addView(buttons);button(buttons,"预览",false,this::preview);button(buttons,"导出 MP4",true,this::movie);
  }
 }
 void spacing(){
  int regen=wall.page()?0:2;
  if(wall.lines==0){slider("两侧间距",2,12,wall.sides,"%",i->change(()->wall.sides=i,regen));return;}
  Typography t=wall.type;
  slider("上下留白",-1,47,t.topMargin,"%",i->change(()->t.topMargin=i,regen));
  slider("左右留白",-1,47,t.verticalMargin,"%",i->change(()->t.verticalMargin=i,regen));
 }
 void signature(){
  input("署名",wall.type.signature,false,s->change(()->{wall.type.signature=s;wall.type.signEnabled=!s.isEmpty();},0));
 }
 // Only the explicit layout picker starts a fresh numeric heading.
 // Editing a title, toggling its visibility, and loading history retain the font.
 void chooseLayout(int layout){
  if(layout==wall.layout&&(layout!=6||!wall.type.custom()))return;
  int regen=wall.page()&&layout>=6?0:2;
  change(()->{
   if(layout==6)wall.type.setFace(false,0,"",null);
   wall.layout=layout;
  },regen);
 }
 void useTemplate(){
  if(wall.type.custom())change(()->wall.type.setFace(false,0,"",null),0);
 }
 void font(boolean sign){
  Typography t=wall.type;
  int[] ids=sign?new int[]{7,8,9,1,2,3,4,5,6}:new int[]{0,7,8,9,1,2,3,4,5,6};
  int current=sign?t.signFont:wall.overlay()?t.titleFont:0,index=-1;String[] names=new String[ids.length];
  for(int i=0;i<ids.length;i++){names[i]=Typography.FACES[ids[i]];if(ids[i]==current)index=i;}
  choose(sign?"署名字体":"标题字体",names,index,i->{
   int id=ids[i];
   if(id==0){useTemplate();return;}
   if(id==6){pick(sign?13:12);return;}
   change(()->{
    t.setFace(sign,id,"",null);
    if(!sign)wall.layout=6;
   },sign||wall.page()?0:2);
  });
 }
 String popular(int k){
  HashMap<String,Integer> counts=new HashMap<>();int top=0;String result="—";for(Photo p:wall.photos){String s=k==0?p.camera:k==1?p.lens:p.mm;if(!s.isEmpty()){int v=counts.getOrDefault(s,0)+1;counts.put(s,v);if(v>top){top=v;result=s;}}}return result;
 }
 void hint(String s){add(options,text(s,13,muted,false),-1,dp(28),0,3);}
 void row(String key,String val,Runnable fn){
  LinearLayout v=line(true);options.addView(v);add(v,text(key,14,ink,false),0,dp(42),1,3);
  TextView b=btn(val+"  ›",false,fn);b.setMaxWidth(dp(184));b.setMinWidth(dp(102));add(v,b,-2,dp(38),0,3);
 }
 interface NumberFn{void set(int value);}
 interface StringFn{void set(String value);}
 void choose(String title,String[] labels,int selected,NumberFn fn){
  new AlertDialog.Builder(this).setTitle(title).setSingleChoiceItems(labels,selected,(d,i)->{d.dismiss();fn.set(i);}).setNegativeButton("取消",null).show();
 }
 void input(String title,String value,boolean numeric,StringFn fn){
  EditText e=new EditText(this);e.setSingleLine();if(numeric)e.setInputType(InputType.TYPE_CLASS_NUMBER);e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(numeric?5:40)});e.setText(value);e.selectAll();
  new AlertDialog.Builder(this).setTitle(title).setView(e).setNegativeButton("取消",null).setPositiveButton("确定",(d,i)->{try{fn.set(e.getText().toString().trim());}catch(Exception ex){toast("请输入有效的数值");}}).show();
 }
 void slider(String title,int min,int max,int value,String suffix,NumberFn fn){
  LinearLayout row=line(true);options.addView(row);TextView t=text(title+"  "+(min== -1&&value== -1?"自动":value+suffix),13,ink,false);row.addView(t,dp(116),dp(44));
  SeekBar sb=new SeekBar(this);sb.setMax(max-min);sb.setProgress(value-min);row.addView(sb,lp(0,dp(44),1));
  sb.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
   public void onStartTrackingTouch(SeekBar v){}
   public void onStopTrackingTouch(SeekBar v){fn.set(min+v.getProgress());}
   public void onProgressChanged(SeekBar v,int n,boolean user){t.setText(title+"  "+(min== -1&&n==0?"自动":(n+min)+suffix));}
  });
 }
 void colorRow(String key,int col,NumberFn fn){row(key,String.format("#%06X",col&0xffffff),()->colorPicker(col,fn));}
 void colorPicker(int col,NumberFn fn){
  LinearLayout l=line(false);l.setPadding(dp(20),dp(10),dp(20),0);TextView sample=text("",16,Color.WHITE,true);sample.setBackgroundColor(col);l.addView(sample,-1,dp(55));
  int[] rgb={Color.red(col),Color.green(col),Color.blue(col)};
  for(int j=0;j<3;j++){final int k=j;SeekBar s=new SeekBar(this);s.setMax(255);s.setProgress(rgb[k]);l.addView(s,-1,dp(48));s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
   public void onProgressChanged(SeekBar v,int n,boolean u){rgb[k]=n;sample.setBackgroundColor(Color.rgb(rgb[0],rgb[1],rgb[2]));}
   public void onStartTrackingTouch(SeekBar v){}public void onStopTrackingTouch(SeekBar v){}
  });}
  new AlertDialog.Builder(this).setTitle("调整颜色 · RGB").setView(l).setNegativeButton("取消",null).setPositiveButton("应用",(d,i)->fn.set(Color.rgb(rgb[0],rgb[1],rgb[2]))).show();
 }
 void select(int i){
  selected=i;status.setText(wall.photos.isEmpty()?"点「＋ 照片」从相册导入":i<0?"点选两张换位   ·   长按编辑   ·   双指缩放":"再点一张交换   ·   点原图取消");stage.invalidate();
 }
 class Stage extends View{
  Bitmap image;float zoom=1,tx,ty,base=1,x0,y0;boolean scaled;int start=-1;
  RectF area=new RectF();Paint p=new Paint(3);GestureDetector taps;ScaleGestureDetector pinch;
  Stage(){super(Main.this);setContentDescription("照片墙预览");
   taps=new GestureDetector(Main.this,new GestureDetector.SimpleOnGestureListener(){
    public boolean onDown(MotionEvent e){return true;}
    public boolean onSingleTapConfirmed(MotionEvent e){if(!busy&&!scaled){if(wall.photos.isEmpty())pick(1);else tap(hit(e));}return true;}
    public boolean onDoubleTap(MotionEvent e){if(zoom>1)reset();else adjust(2.6f,e.getX(),e.getY());return true;}
    public void onLongPress(MotionEvent e){if(!busy&&!scaled&&hit(e)>=0){start=-1;edit(hit(e));}}
    public boolean onScroll(MotionEvent a,MotionEvent b,float dx,float dy){if(!pinch.isInProgress()&&zoom>1){tx-=dx;ty-=dy;invalidate();}return true;}
   });
   pinch=new ScaleGestureDetector(Main.this,new ScaleGestureDetector.SimpleOnScaleGestureListener(){
    public boolean onScale(ScaleGestureDetector d){scaled=true;adjust(zoom*d.getScaleFactor(),d.getFocusX(),d.getFocusY());return true;}
   });
  }
  void adjust(float z,float x,float y){z=Math.max(1,Math.min(8,z));float f=z/zoom;tx=tx*f+(1-f)*(x-getWidth()/2f);ty=ty*f+(1-f)*(y-getHeight()/2f);zoom=z;invalidate();}
  void reset(){zoom=1;tx=ty=0;invalidate();}
  RectF mapped(Cell c){return new RectF(area.left+c.box.left*area.width()/W,area.top+c.box.top*area.height()/H*wall.bodyHeight(image.getWidth())/image.getHeight(),area.left+c.box.right*area.width()/W,area.top+c.box.bottom*area.height()/H*wall.bodyHeight(image.getWidth())/image.getHeight());}
  int hit(MotionEvent e){int i=0;for(Cell c:wall.plan()){if(mapped(c).contains(e.getX(),e.getY()))return i;i++;}return -1;}
  public boolean onTouchEvent(MotionEvent e){
   if(busy)return true;
   if(e.getActionMasked()==0){scaled=false;start=hit(e);x0=e.getX();y0=e.getY();}
   if(e.getPointerCount()>1)scaled=true;
   pinch.onTouchEvent(e);taps.onTouchEvent(e);
   if(e.getActionMasked()==1&&!scaled&&zoom==1&&start>=0&&hit(e)>=0&&hit(e)!=start&&Math.hypot(e.getX()-x0,e.getY()-y0)>dp(12)){select(start);tap(hit(e));}
   return true;
  }
  protected void onDraw(Canvas cv){
   if(image==null)return;
   base=Math.min(getWidth()/(float)image.getWidth(),getHeight()/(float)image.getHeight());
   float w=base*zoom*image.getWidth(),h=base*zoom*image.getHeight();
   float mx=Math.max(0,(w-getWidth())/2),my=Math.max(0,(h-getHeight())/2);
   tx=Math.min(mx,Math.max(-mx,tx));ty=Math.min(my,Math.max(-my,ty));
   float x=(getWidth()-w)/2+tx,y=(getHeight()-h)/2+ty;area.set(x,y,x+w,y+h);
   p.reset();p.setFilterBitmap(true);p.setAntiAlias(true);cv.drawBitmap(image,null,area,p);
   if(wall.photos.isEmpty()){
    p.setColor(0xff9de9cb);p.setTextSize(Math.min(dp(16),w*.048f));p.setTextAlign(Paint.Align.CENTER);p.setFakeBoldText(true);cv.drawText("＋  导入照片",area.centerX(),y+h*.17f,p);
   }
   p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(dp(2));
   if(!busy)for(int j=0;j<wall.plan().size();j++){Cell c=wall.plan().get(j);if(j==selected||c.lock){p.setColor(c.lock?0xffffc350:0xff9de9cb);cv.drawRect(mapped(c),p);}}
  }
 }
 void tap(int i){
  if(i<0||selected==i){select(-1);return;}
  if(wall.plan().get(i).lock){toast("长按可解锁");return;}
  if(selected<0){select(i);return;}
  Cell a=wall.plan().get(selected),b=wall.plan().get(i);
  change(()->{int id=a.id;a.id=b.id;b.id=id;float v=a.scale;a.scale=b.scale;b.scale=v;v=a.fx;a.fx=b.fx;b.fx=v;v=a.fy;a.fy=b.fy;b.fy=v;},0);
 }
 void edit(int j){
  Cell c=wall.plan().get(j);
  new AlertDialog.Builder(this).setItems(new String[]{c.lock?"解锁":"锁定位置","调整大小和位置","替换照片","设置分区","设为背景主照片","移除照片","设为主图"},(d,i)->{
   if(i==0)change(()->c.lock=!c.lock,0);
   if(i==1)adjustCell(c);
   if(i==2){replacement=c.id;pick(2);}
   if(i==3)assign(Collections.singleton(c.id));
   if(i==4)change(()->{wall.cover=wall.photos.get(c.id).uri;wall.layout=3;},2);
   if(i==6)change(()->{wall.hero=wall.photos.get(c.id).uri;if(wall.layout>0&&wall.layout<6)wall.layout=0;wall.pattern=2;},2);
   if(i==5)remove(Collections.singleton(c.id));
  }).show();
 }
 void adjustCell(Cell c){
  LinearLayout l=line(false);l.setPadding(dp(18),0,dp(18),0);Cell temp=c.copy();
  ImageView preview=new ImageView(this);l.addView(preview,-1,dp(180));
  Runnable show=()->{try{float hh=c.box.height()*Board.presets[0]/wall.bodyRatio(),f=640/Math.max(c.box.width(),hh);Bitmap b=Bitmap.createBitmap(Math.max(1,(int)(f*c.box.width())),Math.max(1,(int)(f*hh)),Bitmap.Config.ARGB_8888);b.eraseColor(wall.bg);wall.paintPhoto(new Canvas(b),temp,new RectF(0,0,b.getWidth(),b.getHeight()),false);preview.setImageBitmap(b);}catch(Exception ignored){}};
  show.run();
  for(int i=0;i<3;i++){final int j=i;SeekBar sb=new SeekBar(this);sb.setMax(i==0?50:100);sb.setProgress(Math.round(100*(i==0?c.scale-.5f:i==1?c.fx:c.fy)));l.addView(text(new String[]{"缩放","水平","垂直"}[i],13,ink,false));l.addView(sb,-1,dp(36));sb.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
   public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}
   public void onProgressChanged(SeekBar s,int n,boolean u){if(j==0)temp.scale=.5f+n/100f;if(j==1)temp.fx=n/100f;if(j==2)temp.fy=n/100f;show.run();}
  });}
  new AlertDialog.Builder(this).setView(l).setPositiveButton("应用",(d,i)->change(()->{c.scale=temp.scale;c.fx=temp.fx;c.fy=temp.fy;},0)).setNegativeButton("取消",null).show();
 }
 void library(){library(false);}
 void library(boolean coverOnly){
  if(wall.photos.isEmpty()){pick(1);return;}
  Set<Integer> ids=new HashSet<>();GridView grid=new GridView(this);grid.setNumColumns(3);grid.setPadding(10,10,10,10);
  grid.setAdapter(new BaseAdapter(){
   public int getCount(){return wall.photos.size();}public Object getItem(int i){return wall.photos.get(i);}public long getItemId(int i){return i;}
   public View getView(int i,View old,ViewGroup g){
    ImageView image=new ImageView(Main.this);image.setLayoutParams(new AbsListView.LayoutParams(-1,dp(90)));image.setScaleType(ImageView.ScaleType.FIT_CENTER);image.setPadding(5,5,5,5);image.setBackgroundColor(ids.contains(i)?0xff43bc92:0xff191b20);image.setImageBitmap(wall.photos.get(i).thumb);return image;
   }
  });
  if(coverOnly){
   AlertDialog d=new AlertDialog.Builder(this).setTitle("选择主照片").setView(grid).setNegativeButton("取消",null).create();
   grid.setOnItemClickListener((g,v,i,id)->{d.dismiss();change(()->{wall.cover=wall.photos.get(i).uri;wall.background=null;},0);});d.show();return;
  }
  grid.setOnItemClickListener((g,v,i,id)->{if(!ids.add(i))ids.remove(i);v.setBackgroundColor(ids.contains(i)?0xff43bc92:0xff191b20);});
  new AlertDialog.Builder(this).setTitle("选择照片").setView(grid).setNegativeButton("取消",null).setNeutralButton("分区",(d,i)->assign(ids)).setPositiveButton("移除",(d,i)->remove(ids)).show();
 }
 void assign(Set<Integer> ids){if(ids.isEmpty())return;choose("分配区域",areas,-1,i->change(()->{wall.mode=14;if(i==4)wall.layout=4;else if(wall.layout>0&&wall.layout<4)wall.layout=0;for(int id:ids)wall.photos.get(id).group=i;},2));}
 void remove(Set<Integer> ids){if(ids.isEmpty())return;change(()->{for(int j=wall.photos.size()-1;j>=0;j--)if(ids.contains(j))wall.photos.remove(j);},2);}
 void more(){
  String[] menu={"导入文件夹","撤销","重做","保存工程","打开工程",light?"深色界面":"浅色界面","新建照片墙","使用说明"};
  new AlertDialog.Builder(this).setItems(menu,(d,i)->{
   switch(i){
    case 0:startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).addFlags(65),3);break;
    case 1:history(past,future);break;case 2:history(future,past);break;
    case 3:output("application/octet-stream",wall.year+" 照片墙.sgmobile",7);break;
    case 4:pick(4);break;
    case 5:light=!light;prefs.edit().putBoolean("light",light).apply();build();refresh(false);break;
    case 6:new AlertDialog.Builder(this).setMessage("新建会替换当前进度，继续吗？").setNegativeButton("取消",null).setPositiveButton("新建",(q,k)->change(()->wall=new Wall(getContentResolver()),2)).show();break;
    case 7:new AlertDialog.Builder(this).setTitle("拾光照片墙").setMessage("点选两张或拖动换位，长按可锁定、替换和分区。双击或双指缩放，点提示栏复位。\n\n自动保存最近进度。工程引用本机原图，请保留照片和访问授权。时间排序优先使用拍摄时间。\n\n导出前请确认可用存储空间。背景音乐支持 AAC 编码的 M4A 文件。\n\n城市根据照片 GPS 离线估算。城市数据摘自 www.geonames.org，保留经纬度与名称，部分改用中文别名。许可 https://creativecommons.org/licenses/by/4.0/ 。").setPositiveButton("知道了",null).show();
   }
  }).show();
 }
 void remember(){try{past.addLast(wall.save().toString());while(past.size()>20)past.removeFirst();future.clear();}catch(Exception ignored){}}
 void history(Deque<String> a,Deque<String> b){
  if(a.isEmpty()){toast("没有更多记录");return;}
  run("恢复",()->{String current=wall.save().toString();Map<String,Photo> map=new HashMap<>();for(Photo p:wall.photos)map.put(p.uri,p);wall=Wall.load(getContentResolver(),new JSONObject(a.getLast()),map);b.addLast(current);a.removeLast();},()->refresh(true));
 }
 void refreshLoaded(boolean save){refresh(save);if(wall.type.missingFont())toast("本地字体不可用，已暂用系统字体，请重新选择");}
 void refresh(boolean save){
  try{
   select(-1);stage.image=wall.render(wall.choice,wall.fitWidth(Math.max(960,Math.min(1600,getResources().getDisplayMetrics().widthPixels*2))),false);
   stage.invalidate();bar.removeAllViews();controls();
   if(save){byte[] data=wall.save().toString().getBytes("UTF-8");FileOutputStream out=auto.startWrite();try{out.write(data);auto.finishWrite(out);}catch(Exception e){auto.failWrite(out);throw e;}}
  }catch(OutOfMemoryError memory){toast("内存不足，请关闭其他应用再试");}catch(Exception e){toast("更新失败 "+e.getMessage());}
 }
 void change(Runnable fn,int regen){
  if(regen==2&&wall.plan().stream().anyMatch(c->c.lock)){
   new AlertDialog.Builder(this).setMessage("更改布局会解除位置锁定，继续吗？").setNegativeButton("取消",null).setPositiveButton("继续",(d,i)->{remember();fn.run();wall.generate(false);refresh(true);}).show();return;
  }
  remember();fn.run();if(regen!=0)wall.generate(regen==1);refresh(true);}
 interface Task{void execute()throws Exception;}
 void run(String title,Task task,Runnable done){
  run(title,task,done,msg->{refresh(false);toast("操作失败  "+msg);});
 }
 void run(String title,Task task,Runnable done,StringFn onFailure){
  if(busy)return;busy=true;select(-1);progress=ProgressDialog.show(this,"拾光照片墙",title,true,false);
  executor.execute(()->{
   String fail=null;
   try{task.execute();}catch(OutOfMemoryError e){fail="内存不足，请减少照片或降低导出尺寸";}catch(Exception e){android.util.Log.e("Shiguang",title,e);fail=e instanceof SecurityException?"原图无法访问，请重新导入":str(e.getMessage());}
   String msg=fail;runOnUiThread(()->{if(isDestroyed())return;progress.dismiss();busy=false;if(msg==null)done.run();else onFailure.set(msg.isEmpty()?"请检查原图授权、剩余空间或降低清晰度":msg);});
  });
 }
 void report(String s){runOnUiThread(()->{if(progress!=null&&busy&&!isDestroyed())progress.setMessage(s);});}
 JSONObject readJson(InputStream in)throws Exception{
  ByteArrayOutputStream buf=new ByteArrayOutputStream();byte[] tmp=new byte[8192];int n;while((n=in.read(tmp))!=-1){buf.write(tmp,0,n);if(buf.size()>5000000)throw new IOException("工程过大");}return new JSONObject(buf.toString("UTF-8"));
 }
 void chooseCanvas(){
  choose("画布比例",Board.formats,wall.canvas,i->{
   if(i!=6){change(()->wall.canvas=i,2);return;}
   input("宽 : 高（1:4 至 4:1）",wall.cw+":"+wall.ch,false,s->{
    String[] parts=s.split("[：:xX×/]");
    if(parts.length!=2)throw new IllegalArgumentException();
    int a=Integer.parseInt(parts[0].trim()),b=Integer.parseInt(parts[1].trim());
    if(a<1||b<1||a>10000||b>10000||a>4*b||b>4*a)throw new IllegalArgumentException();
    change(()->{wall.cw=a;wall.ch=b;wall.canvas=6;},2);
   });
  });
 }
 void pick(int code){
  if(code==1||code==2||code==11){
   int remaining=code!=1?1:300-wall.photos.size();
   if(remaining<=0){toast("最多 300 张照片");return;}
   Intent picker=new Intent(MediaStore.ACTION_PICK_IMAGES).setType("image/*").addFlags(65);
   if(remaining>1)picker.putExtra(MediaStore.EXTRA_PICK_IMAGES_MAX,Build.VERSION.SDK_INT>=33?Math.min(remaining,MediaStore.getPickImagesMaxLimit()):Math.min(remaining,100));
   try{startActivityForResult(picker,code);return;}catch(ActivityNotFoundException ignored){}
   Intent gallery=new Intent(Intent.ACTION_PICK,MediaStore.Images.Media.EXTERNAL_CONTENT_URI).putExtra(Intent.EXTRA_ALLOW_MULTIPLE,remaining>1).addFlags(1);
   try{startActivityForResult(gallery,code);return;}catch(ActivityNotFoundException ignored){}
  }
  Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(code==4||code==12||code==13?"*/*":code==5?"audio/*":"image/*").addFlags(65);
  if(code==1)i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);startActivityForResult(i,code);
 }
 void output(String mime,String name,int code){startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(mime).addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,name),code);}
 void tree(Uri root,String id,List<Uri> all,int depth){
  if(depth>12||all.size()>=300)return;
  Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(root,id);
  try(Cursor cursor=getContentResolver().query(children,new String[]{"document_id","mime_type"},null,null,null)){
   while(cursor!=null&&cursor.moveToNext()&&all.size()<300){
    String child=cursor.getString(0),mime=str(cursor.getString(1));
    if(mime.startsWith("image/"))all.add(DocumentsContract.buildDocumentUriUsingTree(root,child));
    else if(mime.equals(DocumentsContract.Document.MIME_TYPE_DIR))tree(root,child,all,depth+1);
   }
  }
 }
 void persist(Uri u){try{getContentResolver().takePersistableUriPermission(u,Intent.FLAG_GRANT_READ_URI_PERMISSION);}catch(Exception ignored){}}
 public void onActivityResult(int code,int result,Intent intent){
  super.onActivityResult(code,result,intent);if(result!=RESULT_OK||intent==null){previewOnly=false;return;}
  Uri uri=intent.getData();ClipData clip=intent.getClipData();
  if((code==12||code==13)&&uri!=null){
   persist(uri);boolean sign=code==13;Typeface[] face=new Typeface[1];
   run("读取字体",()->face[0]=Typography.readFace(getContentResolver(),uri.toString()),()->change(()->{
    wall.type.setFace(sign,6,uri.toString(),face[0]);if(!sign)wall.layout=6;
   },sign||wall.page()?0:2));return;
  }
  if(code==11&&uri!=null){
   persist(uri);Photo[] selectedCover=new Photo[1];
   run("读取主照片",()->selectedCover[0]=wall.read(uri.toString()),()->change(()->{wall.background=selectedCover[0];wall.cover=uri.toString();},0));return;
  }
  if(code==7){run("保存工程",()->{try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){out.write(wall.save().toString().getBytes("UTF-8"));}},()->toast("工程已保存"));return;}
  if(code==4){remember();run("打开工程",()->{try(InputStream in=getContentResolver().openInputStream(uri)){wall=Wall.load(getContentResolver(),readJson(in),new HashMap<>());}},()->refreshLoaded(true));return;}
  if(code==5){persist(uri);music=uri.toString();controls();return;}
  if((code==8||code==9||code==10)&&uri==null){previewOnly=false;toast("未选择保存位置");return;}
  if(code==8){exportImages(uri);return;}
  if(code==9){exportMovie(uri);return;}
  if(code==10){exportImages(uri);return;}
  if(code!=1&&code!=2&&code!=3)return;
  List<Uri> uris=new ArrayList<>();if(clip!=null){for(int i=0;i<clip.getItemCount();i++)uris.add(clip.getItemAt(i).getUri());}else if(uri!=null&&code!=3)uris.add(uri);
  remember();int[] added={0};
  run("读取照片",()->{
   if(code==3){persist(uri);tree(uri,DocumentsContract.getTreeDocumentId(uri),uris,0);}
   Set<String> seen=new HashSet<>();for(Photo p:wall.photos)seen.add(p.uri);
   ArrayList<Photo> input=new ArrayList<>();
   for(Uri u:uris){
    if(u==null||!seen.add(u.toString()))continue;
    if(code!=2&&wall.photos.size()+input.size()>=300)break;
    if(code!=3)persist(u);
    try{input.add(wall.read(u.toString()));}catch(Exception skip){continue;}
    if(input.size()%5==0)report("正在读取  "+input.size()+" / "+uris.size());
   }
   added[0]=input.size();if(input.isEmpty())return;
   if(code==2&&replacement>=0&&replacement<wall.photos.size()){String old=wall.photos.get(replacement).uri;
    if(wall.hero.equals(old))wall.hero=input.get(0).uri;
    if(wall.cover.equals(old))wall.cover=input.get(0).uri;
    wall.photos.set(replacement,input.get(0));}
   else{wall.photos.addAll(input);wall.generate(false);}
  },()->{refresh(true);if(added[0]<uris.size()||added[0]==0)toast("已导入 "+added[0]+" 张，跳过重复或不可读的文件，最多 300 张");});
 }
 void exportDialog(){
  if(wall.photos.isEmpty()){toast("请先导入照片");return;}
  LinearLayout l=line(false);l.setPadding(dp(20),0,dp(20),dp(8));Spinner size=new Spinner(this);
  int[] widths={1920,3840,W,7680,0};String[] labels={"高清 · 1920","4K · 3840","原始 · 6938","8K · 7680","自定义长边"};
  size.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,labels));int idx=4;for(int j=0;j<4;j++)if(widths[j]==width)idx=j;size.setSelection(idx);l.addView(size,-1,dp(52));
  EditText custom=new EditText(this);custom.setInputType(InputType.TYPE_CLASS_NUMBER);custom.setText(""+width);l.addView(custom);
  size.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onNothingSelected(AdapterView<?> a){}public void onItemSelected(AdapterView<?> a,View v,int i,long id){custom.setVisibility(i==4?0:8);}});
  Switch format=new Switch(this);format.setText("PNG 无损（关闭为 JPG）");format.setChecked(png);l.addView(format,-1,dp(48));
  TextView qt=new TextView(this);qt.setText("JPG 质量  "+quality);l.addView(qt);
  SeekBar q=new SeekBar(this);q.setMax(99);q.setProgress(quality-1);l.addView(q,-1,dp(40));
  q.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onStartTrackingTouch(SeekBar v){}public void onStopTrackingTouch(SeekBar v){}public void onProgressChanged(SeekBar s,int n,boolean u){qt.setText("JPG 质量  "+(n+1));}});
  format.setOnCheckedChangeListener((b,v)->{q.setEnabled(!v);qt.setAlpha(v?.4f:1);});q.setEnabled(!png);qt.setAlpha(png?.4f:1);
  CheckBox all=new CheckBox(this);all.setText("批量导出三套方案");all.setChecked(batch);l.addView(all);
  new AlertDialog.Builder(this).setTitle("导出图片").setView(l).setNegativeButton("取消",null).setPositiveButton("保存",(d,i)->{
   int n=widths[size.getSelectedItemPosition()];if(n==0)try{n=Integer.parseInt(custom.getText().toString());}catch(Exception ignored){}
   if(n<640||n>8192){toast("长边范围 640–8192");return;}
   width=n;quality=q.getProgress()+1;png=format.isChecked();batch=all.isChecked();
   if(Build.VERSION.SDK_INT>=29)exportImages(null);
   else if(batch)startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE),10);
   else output(png?"image/png":"image/jpeg","拾光照片墙_"+wall.year+(png?".png":".jpg"),8);
  }).show();
 }
 // Keep an actionable result instead of a short toast. Android 10+ publishes
 // only after the stream closed and MediaStore confirmed a non-empty file.
 static class ExportResult {
  Uri uri;String mime="",where="",name="",size="";int count;
 }
 static class Destination {
  Uri uri;String where,name;boolean managed;
 }
 Destination destination(Uri requested,String name,String mime,boolean video)throws IOException{
  Destination d=new Destination();d.name=name;
  if(requested!=null){
   d.uri=batch&&!video?DocumentsContract.createDocument(getContentResolver(),
    DocumentsContract.buildDocumentUriUsingTree(requested,DocumentsContract.getTreeDocumentId(requested)),mime,name):requested;
   d.where="所选文件夹";
   if(d.uri==null)throw new IOException("无法在所选文件夹创建文件");
   return d;
  }
  d.managed=true;
  String folder=(video?Environment.DIRECTORY_MOVIES:Environment.DIRECTORY_PICTURES)+"/拾光照片墙";
  ContentValues v=new ContentValues();v.put(MediaStore.MediaColumns.DISPLAY_NAME,name);
  v.put(MediaStore.MediaColumns.MIME_TYPE,mime);v.put(MediaStore.MediaColumns.IS_PENDING,1);
  v.put(MediaStore.MediaColumns.RELATIVE_PATH,folder);
  try{
   d.uri=getContentResolver().insert(video?MediaStore.Video.Media.EXTERNAL_CONTENT_URI:MediaStore.Images.Media.EXTERNAL_CONTENT_URI,v);
  }catch(RuntimeException unavailable){android.util.Log.w("Shiguang","相册不可写",unavailable);}
  if(d.uri==null){
   folder=Environment.DIRECTORY_DOWNLOADS+"/拾光照片墙";
   v.put(MediaStore.MediaColumns.RELATIVE_PATH,folder);d.uri=getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,v);
  }
  if(d.uri==null)throw new IOException("无法创建文件，请选择其他文件夹");
  d.where=folder;return d;
 }
 interface WriteFile{void write(OutputStream stream)throws Exception;}
 void saveFile(Destination d,String mime,WriteFile fn,ExportResult result)throws Exception{
  ContentResolver cr=getContentResolver();boolean ok=false;
  try{
   try(OutputStream out=cr.openOutputStream(d.uri,"wt")){
    if(out==null)throw new IOException("存储空间不可用");
    fn.write(out);out.flush();
   }
   if(d.managed){
    try(android.os.ParcelFileDescriptor fd=cr.openFileDescriptor(d.uri,"r")){
     if(fd==null||fd.getStatSize()==0)throw new IOException("文件未写入，请检查剩余空间");
    }
    ContentValues v=new ContentValues();v.put(MediaStore.MediaColumns.IS_PENDING,0);
    if(cr.update(d.uri,v,null,null)<1)throw new IOException("系统未确认保存，请选择其他文件夹");
   }
   ok=true;
   try(Cursor c=cr.query(d.uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){
    if(c!=null&&c.moveToFirst()&&!c.isNull(0))d.name=c.getString(0);
   }catch(Exception ignored){}
   result.uri=d.uri;result.mime=mime;result.where=d.where;result.name=d.name;result.count++;
  }finally{
   if(d.managed&&!ok)try{cr.delete(d.uri,null,null);}catch(Exception ignored){}
  }
 }
 void showSaved(ExportResult result){
  String title=result.count>1?"已保存 "+result.count+" 张照片":"已保存";
  String caption=result.where+"\n"+(result.count>1?"最后一张 · ":"")+result.name+"\n"+result.size;
  new AlertDialog.Builder(this).setTitle(title).setMessage(caption)
   .setNegativeButton("完成",null).setPositiveButton(result.count>1?"查看最后一张":"打开", (d,i)->{
    Intent view=new Intent(Intent.ACTION_VIEW).setDataAndType(result.uri,result.mime).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    try{startActivity(view);}catch(Exception e){
     new AlertDialog.Builder(this).setTitle("请在相册或文件管理中查看").setMessage(caption).setPositiveButton("知道了",null).show();
    }
   }).show();
 }
 void chooseExport(boolean video){
  if(video)output("video/mp4","拾光_"+wall.year+".mp4",9);
  else if(batch)startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE),10);
  else output(png?"image/png":"image/jpeg","拾光照片墙_"+wall.year+(png?".png":".jpg"),8);
 }
 void exportTask(boolean video,ExportResult result,Task task){
  if(busy)return;
  getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
  run(video?"准备视频":"生成高清图片",task,()->{
   getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
   showSaved(result);
  },reason->{
   getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
   if(result.count>0)reason="已保存 "+result.count+" 张至 "+result.where+"\n"+reason;
   final Runnable retry=()->{if(Build.VERSION.SDK_INT<29)chooseExport(video);else if(video)exportMovie(null);else exportImages(null);};
   AlertDialog.Builder b=new AlertDialog.Builder(this).setTitle("导出未完成").setMessage(reason)
    .setNegativeButton("关闭",null).setPositiveButton("重试",(d,i)->retry.run());
   b.setNeutralButton("更多方式",(d,i)->{
    String[] labels={"另存到文件夹",video?"改用 720p":"改用高清 JPG","用预览图导出"};
    new AlertDialog.Builder(this).setTitle("重新导出").setItems(labels,(q,k)->{
     if(k==0)chooseExport(video);
     if(k==1){if(video){videoWidth=1280;controls();}else{width=1920;png=false;}retry.run();}
     if(k==2){
      if(video){videoWidth=1280;controls();}else width=1920;
      previewOnly=true;retry.run();
     }
    }).show();
   }).show();
  });
 }
 boolean previewOnly;
 void exportImages(Uri dest){
  ExportResult result=new ExportResult();final boolean previews=previewOnly;previewOnly=false;
  exportTask(false,result,()->{
   String mime=png?"image/png":"image/jpeg";long time=System.currentTimeMillis();
   for(int i=0;i<(batch?3:1);i++){
    int k=batch?i:wall.choice;report("导出方案 "+(k+1));
    int w=wall.fitWidth(width);
    if(w*(long)wall.bodyHeight(w)*4>Runtime.getRuntime().maxMemory()*.75)
     throw new IOException("当前画布超过设备内存，请降低尺寸");
    Bitmap image=wall.render(k,w,!previews);
    try{
     String name="拾光_"+wall.year+"_"+time+"_"+(k+1)+(png?".png":".jpg");
     result.size=image.getWidth()+" × "+image.getHeight()+" px"+(previews?" · 使用预览图":"");
     saveFile(destination(dest,name,mime,false),mime,out->{
      if(!image.compress(png?Bitmap.CompressFormat.PNG:Bitmap.CompressFormat.JPEG,quality,out))throw new IOException("图片写入失败");
     },result);
    }finally{image.recycle();}
   }
  });
 }
 int[] videoSize(int edge){
  float a=wall.follow?wall.outputRatio():portrait?9f/16:16f/9;
  return new int[]{2*Math.round(edge*Math.min(1,a)/2),2*Math.round(edge/Math.max(1,a)/2)};
 }
 void preview(){
  if(wall.photos.isEmpty()){toast("请先导入照片");return;}
  try{
   int[] dims=videoSize(640);Movie scene=new Movie(wall,animation,dims[0],dims[1],false,music,duration);
   ImageView v=new ImageView(this);v.setAdjustViewBounds(true);
   Dialog d=new AlertDialog.Builder(this).setTitle(effects[animation]).setView(v).setPositiveButton("关闭",null).create();d.show();
   d.setOnDismissListener(ignored->{v.setImageDrawable(null);scene.recycle();});
   long start=SystemClock.uptimeMillis();
   v.post(new Runnable(){public void run(){if(!d.isShowing())return;float t=Math.min(1,(SystemClock.uptimeMillis()-start)/(duration*1000f));scene.frame(t);v.setImageBitmap(scene.image);v.invalidate();if(t<1)v.postDelayed(this,40);}});
  }catch(OutOfMemoryError e){toast("内存不足，请稍后重试");}catch(Exception e){toast(str(e.getMessage()));}
 }
 void movie(){
  if(wall.photos.isEmpty()){toast("请先导入照片");return;}
  if(animation==6&&music.isEmpty()){toast("请先选择 M4A 音乐");return;}
  if(Build.VERSION.SDK_INT>=29)exportMovie(null);else output("video/mp4","拾光_"+wall.year+".mp4",9);
 }
 void exportMovie(Uri dest){
  ExportResult result=new ExportResult();final boolean previews=previewOnly;previewOnly=false;
  exportTask(true,result,()->{
   File temp=File.createTempFile("sgm",".mp4",getCacheDir());
   try{
    int[] dims=videoSize(videoWidth);
    // Prefer exact dimensions and a second encoder over dropping resolution.
    // Some hardware encoders only accept a multiple of 8/16 pixels.
    Movie.Encoder encoder=Movie.encoder(dims[0],dims[1],0);
    if(encoder==null)throw new IOException("当前设备不支持此视频尺寸，请降低清晰度");
    Movie scene=new Movie(wall,animation,encoder.width,encoder.height,!previews,music,duration);
    try{
     try{scene.encode(temp,duration,i->report("正在制作视频  "+i+"%"),encoder);}
     catch(IOException|IllegalArgumentException|IllegalStateException problem){
      Movie.Encoder fallback=Movie.encoder(encoder.width,encoder.height,1);
      if(fallback==null||fallback.width!=encoder.width||fallback.height!=encoder.height)throw problem;
      report("正在切换视频编码器");
      scene.encode(temp,duration,i->report("正在制作视频  "+i+"%"),fallback);
     }
    }finally{scene.recycle();}
    if(temp.length()==0)throw new IOException("生成的视频为空，请重试");
    result.size=encoder.width+" × "+encoder.height+" px"+(previews?" · 使用预览图":"");
    String name="拾光_"+wall.year+"_"+System.currentTimeMillis()+".mp4";
    saveFile(destination(dest,name,"video/mp4",true),"video/mp4",out->{
     try(InputStream in=new FileInputStream(temp)){
      byte[] buf=new byte[65536];int n;while((n=in.read(buf))>0)out.write(buf,0,n);
     }
    },result);
   }finally{temp.delete();}
  });
 }
}
