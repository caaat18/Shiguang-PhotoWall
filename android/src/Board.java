package cn.shiguang.photowall;
import android.graphics.RectF;
import java.util.*;
import static cn.shiguang.photowall.Wall.*;

class Board {
 static final String[] formats={"原模板","16 ∶ 9","4 ∶ 3","1 ∶ 1","3 ∶ 4","9 ∶ 16","自定义","智能适配"};
 static final float[] presets={W/(float)H,16f/9,4f/3,1,.75f,9f/16};
 static final String[] patterns={"智能排版","整齐网格","主图突出"};
 static final String[] lines={"单行","双行","竖排"};
 // Keep old project coordinates. Only the physical aspect and glyph placement change.
 static ArrayList<Zone> transform(Wall w,ArrayList<Zone> src,int[] xs,int[] ends){
  if(w.bodyRatio()==presets[0]&&w.lines==0&&w.size==100&&w.dx==0&&w.dy==0)return src;
  ArrayList<Zone> out=new ArrayList<>();
  int cols=4>>w.lines,rows=4/cols;
  float a=w.bodyRatio(),gap=(W-2*w.margin()-4297)/3225f,unit=(B-Y)/1075f;
  float bw=cols+gap*(cols-1),bh=rows*unit+.36f*(rows-1);
  float scale=Math.min(Math.min(.97f/bw,.96f/a/bh),w.size*.01f*Math.min((1-w.sides*.02f)/bw,(rows==1?.66f:.84f)/a/bh));
  // Recompute both the glyphs and the surrounding openings. A manual
  // margin is independent of the aspect-fit constraint on the other axis.
  float dw=W*scale,dh=H*a*scale;
  if(rows>1&&w.type.verticalMargin>=0)dw=W*(1-w.type.verticalMargin*.02f)/bw;
  if(rows>1&&w.type.topMargin>=0)dh=H*(1-w.type.topMargin*.02f)/bh;
  float left=Math.max(0,W-dw*bw)*(.5f+w.dx/200f),top=Math.max(0,H-dh*bh)*(.5f+w.dy/200f),prev=0;
  for(int j=0;j<rows;j++){
   float y=top+j*(unit+.36f)*dh,bottom=y+unit*dh,edge=0;
   if(y>prev)out.add(new Zone(0,prev,W,y,false));
   prev=bottom;
   for(int k=0;k<cols;k++){
    int i=j*cols+k;
    float x=left+k*(1+gap)*dw,f=dw/(ends[i]-xs[i]);
    if(x>edge)out.add(new Zone(edge,y,x,bottom,false));
    edge=x+dw;
    for(Zone z:src)if(z.left>=xs[i]&&z.right<=ends[i])
     out.add(new Zone(x+(z.left-xs[i])*f,y+(z.top-Y)*dh/1075,x+(z.right-xs[i])*f,y+(z.bottom-Y)*dh/1075,z.inner));
   }
   if(edge<W)out.add(new Zone(edge,y,W,bottom,false));
  }
  if(prev<H)out.add(new Zone(0,prev,W,H,false));
  out.removeIf(z->z.width()<.01f||z.height()<.01f);
  return out;
 }
 // Search both horizontal and vertical strips before allocating any bitmaps.
 static class Fit {
  boolean flip;int bands;double cost=Double.MAX_VALUE,natural;
  Fit(Wall w,List<Integer> ids,double target,boolean grid){
   int n=ids.size();double[] sums=new double[n+1];
   for(boolean f:new boolean[]{false,true}){
    double a=f?1/target:target;
    for(int i=0;i<n;i++){double r=w.photos.get(ids.get(i)).r;sums[i+1]=sums[i]+(f?1/r:r);}
    int mid=Math.min(n,(int)Math.round(Math.sqrt(sums[n]/a)));
    for(int m=Math.max(1,mid-3);m<=Math.min(n,mid+3);m++){
     double depth=0,score=0;
     for(int j=0;j<m;j++){
      int l=j*n/m,b=(j+1)*n/m;
      depth+=1/(sums[b]-sums[l]);
      if(grid)for(int i=l;i<b;i++)score+=Math.abs(Math.log(a*m/(b-l)/(sums[i+1]-sums[i])))/n;
     }
     if(grid){if(n%m!=0)score+=.18;}
     else{
      score=Math.abs(Math.log(depth*a));
      for(int j=0;j<m;j++)score+=.24*Math.abs(Math.log(m/depth/(sums[(j+1)*n/m]-sums[j*n/m])))/m;
     }
     if(score<cost){cost=score;bands=m;flip=f;natural=f?depth:1/depth;}
    }
   }
  }
 }
 static float adaptive(Wall w){
  int n=w.photos.size();if(n==0||n>32)return presets[0];
  List<Integer> ids=new ArrayList<>();double avg=0;
  for(int i=0;i<n;i++){ids.add(i);avg+=Math.log(w.photos.get(i).r);}
  double target=Math.min(1.8,Math.max(.65,1.22*Math.exp(.65*avg/n)));
  return (float)Math.max(.25,Math.min(4,new Fit(w,ids,target,false).natural));
 }
 static ArrayList<Cell> mosaic(Wall w,ArrayList<Integer> ids,Random rng){
  Collections.shuffle(ids,rng);
  boolean sorted=w.mode>0&&w.mode!=5&&w.mode<13;
  if(sorted)ids.sort(Comparator.comparingDouble(i->w.key(w.photos.get(i))));
  ArrayList<Cell> cells=new ArrayList<>();
  float x=0,y=0;double a=w.bodyRatio();
  if(w.pattern==2&&ids.size()>1){
   int k=0;for(int i=0;i<ids.size();i++)if(w.photos.get(ids.get(i)).uri.equals(w.hero)){k=i;break;}
   int id=ids.remove(k);double q=w.photos.get(id).r;
   float fraction=(float)Math.min(.61,Math.max(ids.size()==1?.57:ids.size()<4?.42:.29,Math.min(q/a,a/q)));
   if(a>=q){x=W*fraction;a*=1-fraction;}else{y=H*fraction;a/=1-fraction;}
   cells.add(new Cell(new RectF(0,0,x==0?W:x,y==0?H:y),id,false));
  }
  int start=cells.size(),n=ids.size();boolean grid=w.pattern==1;
  Fit fit=new Fit(w,ids,a,grid);
  if(!grid&&!sorted&&n<=32&&w.mode!=14){
   ArrayList<Integer> test=new ArrayList<>(ids);
   for(int i=0;i<8&&fit.cost>.03;i++){
    Collections.shuffle(test,rng);Fit next=new Fit(w,test,a,false);
    if(next.cost<fit.cost){fit=next;ids=new ArrayList<>(test);}
   }
  }
  int m=fit.bands;double[] d=new double[m],values=new double[n];double total=0;
  for(int j=0;j<m;j++){
   double sum=0;
   for(int i=j*n/m;i<(j+1)*n/m;i++){double q=w.photos.get(ids.get(i)).r;sum+=values[i]=grid?1:fit.flip?1/q:q;}
   total+=d[j]=grid?1:1/sum;
  }
  float t=0;
  for(int j=0;j<m;j++){
   int l=j*n/m,b=(j+1)*n/m;
   float bottom=j==m-1?1:t+(float)(d[j]/total),u=0;
   for(int i=l;i<b;i++){
    float end=i==b-1?1:u+(grid?1f/(b-l):(float)(values[i]*d[j]));
    RectF r=fit.flip?new RectF(t,u,bottom,end):new RectF(u,t,end,bottom);
    r.set(x+(W-x)*r.left,y+(H-y)*r.top,x+(W-x)*r.right,y+(H-y)*r.bottom);
    cells.add(new Cell(r,ids.get(i),false));u=end;
   }
   t=bottom;
  }
  if(sorted||w.mode==14){
   List<Cell> rest=cells.subList(start,cells.size());
   if(w.mode==14)ids.sort(Comparator.comparingInt(i->{int g=w.photos.get(i).group;return g==0?2:g;}));
   rest.sort(Comparator.comparingDouble(c->w.mode==14?c.box.centerY():w.location(c)));
   for(int i=0;i<n;i++)rest.get(i).id=ids.get(i);
  }
  return cells;
 }
}
