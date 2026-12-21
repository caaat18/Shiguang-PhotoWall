"""Canvas proportions and edge-to-edge layouts. Project boxes stay in legacy coordinates."""
import math, statistics
from bisect import bisect_left

W,H=6938,3800
presets=[W/H,16/9,4/3,1,3/4,9/16]
choices=['原模板','16 ∶ 9','4 ∶ 3','1 ∶ 1','3 ∶ 4','9 ∶ 16','自定义','智能适配']

def aspect(s):
    k=s.get('canvas',0)
    if k==7:return s.get('adaptive',W/H)
    if k==6:return s['cw']/s['ch']
    return presets[k]

def body_ratio(s):
    # For explicit ratios the information strip is inside the requested size.
    a=aspect(s)
    return 1/(1/a-.068) if s.get('canvas') and s.get('footer') else a

def body_height(s,w):
    return round(w/aspect(s))-(round(.068*w) if s.get('canvas') and s.get('footer') else 0)

def preview_width(s,long):
    return max(1,round(long*min(1,aspect(s))))

def rows(values,target,grid=False):
    """Try equal-count and aspect-balanced bands on both axes."""
    n=len(values)
    best=float('inf')
    for flip in (False,True):
        a=1/target if flip else target
        v=[1/q for q in values] if flip else values
        prefix=[0]
        for q in v:prefix.append(prefix[-1]+q)
        mid=round(math.sqrt(prefix[-1]/a))
        for count in range(max(1,min(mid,n)-3),min(n,mid+3)+1):
            for balanced in ([False] if grid else [True,False]):
                ends=[0]
                for j in range(1,count):
                    if balanced:
                        goal=prefix[-1]*j/count
                        k=bisect_left(prefix,goal)
                        if prefix[k]-goal>goal-prefix[k-1]:k-=1
                    else:k=round(n*j/count)
                    ends.append(max(ends[-1]+1,min(k,n-count+j)))
                ends.append(n)
                bands=list(zip(ends,ends[1:]))
                heights=[1/(prefix[r]-prefix[l]) for l,r in bands]
                natural=1/sum(heights)
                if grid:
                    cost=sum(abs(math.log(a*count/(r-l)/v[i])) for l,r in bands for i in range(l,r))/n
                    cost+=.18*(n%count!=0)
                else:
                    spread=sum(abs(math.log(h*count*natural)) for h in heights)/count
                    cost=abs(math.log(natural/a))+.24*spread
                if cost<best:
                    best=cost
                    answer=flip,bands,heights,v,natural
    return answer

def auto_aspect(values):
    if not values:return W/H
    if len(values)>32:return W/H
    target=max(.65,min(1.8,statistics.geometric_mean(values)**.65*1.22))
    flip,_,_,_,a=rows(values,target)
    return max(.25,min(4,1/a if flip else a))

def mosaic(plan,meta,s):
    if not plan:return
    pattern=s.get('pattern',0)
    area=[0,0,W,H]
    ratio=body_ratio(s)
    if pattern==2 and len(plan)>1:
        hero=next((p for p in plan if p['p']==s.get('cover')),plan[0])
        plan=[p for p in plan if p is not hero]
        q=meta[hero['p']]['r']
        # Use the long edge for the featured strip and reflow the remaining images.
        minimum=.57 if len(plan)==1 else .42 if len(plan)<=3 else .29
        frac=min(.61,max(minimum,min(q/ratio,ratio/q)))
        if ratio>=q:
            area[0]=W*frac;hero['box']=[0,0,area[0],H]
        else:
            area[1]=H*frac;hero['box']=[0,0,W,area[1]]
        ratio*=1-frac if area[0] else 1/(1-frac)
    grid=pattern==1
    def solve(items):
        return rows([meta[p['p']]['r'] for p in items],ratio,grid)
    answer=solve(plan)
    if not grid and 2<len(plan)<=32 and s['mode'] in (0,5):
        # Try different neighbours before resorting to edge extension.
        def loss(fit):
            flip,_,_,_,a=fit
            return abs(math.log((1/a if flip else a)/ratio))
        best=loss(answer)
        for step in range(1,min(10,len(plan))):
            if best<.025:break
            candidate=plan[step:]+plan[:step]
            fit=solve(candidate)
            if loss(fit)<best:
                best=loss(fit);answer=fit;plan=candidate
    flip,bands,heights,v,natural=answer
    x,y,r,b=area
    def point(u,t):
        if flip:u,t=t,u
        return [x+u*(r-x),y+t*(b-y)]
    t=0
    for j,(l,end) in enumerate(bands):
        bottom=1 if end==len(plan) else t+(1/len(bands) if grid else heights[j]*natural)
        u=0
        for i in range(l,end):
            right=1 if i==end-1 else u+(1/(end-l) if grid else v[i]*heights[j])
            plan[i]['box']=point(u,t)+point(right,bottom)
            u=right
        t=bottom

def typography(s,geometry,starts,widths):
    """Map the four original glyphs and their openings into one, two or four lines."""
    outer,bars=geometry(s['year'],s.get('sides',4))
    if body_ratio(s)==W/H and not any(s.get(k,0) for k in ('lines','dx','dy')) and s.get('size',100)==100:
        return outer,bars
    a=body_ratio(s)
    cols=[4,2,1][s.get('lines',0)]
    lines=4//cols
    space=(W-2*starts[0]-sum(widths))/3/1075
    unit=1565/1075
    bw=cols+(cols-1)*space
    bh=lines*unit+(lines-1)*.36
    scale=min((1-2*s.get('sides',4)/100)/bw,(.84 if lines>1 else .66)/a/bh)*s.get('size',100)/100
    scale=min(scale,.97/bw,.96/a/bh)
    dw=scale*W;dh=scale*a*H
    # A tall stack often hits the height limit first. Manual margins must
    # change each axis independently, including in embedded photo layouts.
    if lines>1:
        if s.get('verticalMargin',-1)>=0:
            dw=(1-s['verticalMargin']/50)*W/bw
        if s.get('topMargin',-1)>=0:
            dh=(1-s['topMargin']/50)*H/bh
    left=(W-dw*bw)*(.5+s.get('dx',0)/200)
    top=(H-dh*bh)*(.5+s.get('dy',0)/200)
    outer2=[];bars2=[]
    prev=0
    for j in range(lines):
        y=top+j*(unit+.36)*dh
        bottom=y+unit*dh
        outer2.append((0,prev,W,y));prev=bottom
        edge=0
        for k in range(cols):
            i=j*cols+k
            x=left+k*(1+space)*dw
            outer2.append((edge,y,x,bottom));edge=x+dw
            for source,dest in [(bars,bars2),(outer,outer2)]:
                for l,t,r,b in source:
                    if starts[i]<=l<r<=starts[i]+widths[i]:
                        dest.append((x+(l-starts[i])*dw/widths[i],y+(t-1117)*dh/1075,
                                     x+(r-starts[i])*dw/widths[i],y+(b-1117)*dh/1075))
        outer2.append((edge,y,W,bottom))
    outer2.append((0,prev,W,H))
    return [z for z in outer2 if z[2]-z[0]>.001 and z[3]-z[1]>.001],bars2
