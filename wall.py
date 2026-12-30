from studio import *
import colorwall
import board
from PIL import Image, ImageOps, ImageDraw
import os, math, random, colorsys, statistics, datetime
from functools import lru_cache

W,H=6938,3800
Y,B=1117,2682
xs=[274,2047,3819,5588]
segments=['abcdef','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg']
modes=['均衡分散','冷色 → 暖色','暖色 → 冷色','明亮 → 暗沉','暗沉 → 明亮','随机排列','拍摄时间','四季流转','十二个月','昼夜交替','彩虹渐变','中心扩散','对角线渐变','黄金比例','自定义分区']
default=['#fb7099','#ffaa7e','#fedc46']
widths=(1075,1072,1075,1075)
def digit_starts(sides):
    if sides==4:return xs  # preserve original template coordinates
    left=round(W*sides/100)
    space=W-2*left-sum(widths)
    return [left+sum(widths[:i])+round(i*space/3) for i in range(4)]

def geometry(year,sides=4):
    zones=[(0,0,W,Y),(0,B,W,H)]
    bars=[]
    prev=0
    for x,width,d in zip(digit_starts(sides),widths,year):
        end=x+width
        zones.append((prev,Y,x,B))
        prev=end
        s=segments[int(d)]
        a,b=x+297,end-297
        if d=='0':
            bars.extend([(x,Y,end,1414),(x,2379,end,B),(x,1414,a,2379),(b,1414,end,2379)])
            zones.append((a,1414,b,2379))
            continue
        if d=='7':
            bars.extend([(x,Y,end,1414),(b,1414,end,B)])
            zones.append((x,1414,b,B))
            continue
        if d=='4':
            bars.extend([(x,Y,a,1747),(b,Y,end,B),(x,1747,b,2045)])
            zones.extend([(a,Y,b,1747),(x,2045,b,B)])
            continue
        if d=='1':
            zones.append((x,Y,b,B))
            bars.append((b,Y,end,B))
            continue
        for k,t,u in [('a',Y,1414),('g',1747,2045),('d',2379,B)]:
            (bars if k in s else zones).append((x,t,end,u))
        for l,r,t,u in [('f','b',1414,1747),('e','c',2045,2379)]:
            if l in s:bars.append((x,t,a,u))
            if r in s:bars.append((b,t,end,u))
            zones.append((a if l in s else x,t,b if r in s else end,u))
    zones.append((prev,Y,W,B))
    # Join vertical openings with the same edges
    out=[]
    for x,y,r,b in sorted(zones):
        if out and out[-1][0]==x and out[-1][2:]==(r,y):
            out[-1]=(x,out[-1][1],r,b)
        else:out.append((x,y,r,b))
    return out,bars

def read(path,size):
    with Image.open(path) as im:
        im.draft('RGB',(size//2,size//2))
        im.thumbnail((size,size),Image.Resampling.LANCZOS)
        im=ImageOps.exif_transpose(im)
        if 'A' in im.getbands() or 'transparency' in im.info:
            im=im.convert('RGBA')
            base=Image.new('RGB',im.size,'white')
            base.paste(im,mask=im.getchannel('A'))
            return base
        return im.convert('RGB')

@lru_cache(maxsize=128)
def thumb(p,mtime):
    return read(p,400)

def info(p):
    m=os.stat(p).st_mtime_ns
    im=thumb(p,m)
    date=m/1e9;taken=False;details={}
    try:
        with Image.open(p) as src:
            ex=src.getexif();details=exifdetails(ex)
            dt=ex.get_ifd(34665).get(36867) or ex.get(306)
            if dt:date=datetime.datetime.strptime(dt,'%Y:%m:%d %H:%M:%S').timestamp();taken=True
    except Exception:pass
    pixels=list(im.resize((12,12)).get_flattened_data())
    c=tuple(sum(q)/len(q) for q in zip(*pixels))
    red,g,b=c
    vivid=sorted(pixels,key=lambda v:max(v)-min(v))[-36:]
    color=[sum(q)/len(q) for q in zip(*vivid)]
    return dict(**details,taken=taken,r=im.width/im.height,c=c,t=(red-b)*.7+(color[0]-color[2])*.3,l=.299*red+.587*g+.114*b,date=date,m=m,color=color)

def palettes(meta):
    if not meta:return [default]
    colors=[v['color'] for v in meta.values()]
    # Cluster the more saturated pixels of every photograph
    colors.sort(key=lambda c:c[0]-c[2])
    centers=[colors[int((len(colors)-1)*i/2)] for i in range(3)]
    for _ in range(7):
        groups=[[] for c in centers]
        for c in colors:groups[min(range(3),key=lambda j:math.dist(c,centers[j]))].append(c)
        centers=[list(map(statistics.mean,zip(*g))) if g else c for g,c in zip(groups,centers)]
    def tint(c,l,shift=0):
        h,_,s=colorsys.rgb_to_hls(*[v/255 for v in c])
        return '#%02x%02x%02x'%tuple(round(255*v) for v in colorsys.hls_to_rgb((h+shift)%1,l,max(.38,min(.88,s*1.3))))
    main=centers[max(range(3),key=lambda j:len(groups[j]))]
    return [[tint(c,l) for c,l in zip(centers,[.44,.63,.75])],
        [tint(main,l,k) for l,k in [(.36,-.07),(.56,0),(.79,.07)]],
        [tint(c,l,.5) for c,l in zip(centers[::-1],[.73,.61,.46])]]

def shape(state):
    return board.typography(state,geometry,digit_starts(state.get('sides',4)),widths)

def full_page(s,n):
    k=s.get('layout',0)
    return k in (6,7,8) or (k==0 and (s.get('pattern') or (not s.get('repeat') and n<max(32,len(shape(s)[0])+6))))

def zones_for(state):
    outer,inner=shape(state)
    k=state.get('layout',0)
    if k in (6,7):return [(0,0,W,H)]
    if k in (1,2,3):return inner
    if k in (4,5):return outer+inner
    if state['mode']==13:
        out=[]
        for x,y,r,b in outer:
            if r-x==W:
                mid=round(W*(.382 if y==0 else .618))
                out.extend([(0,y,mid,b),(mid,y,W,b)])
            else:out.append((x,y,r,b))
        return out
    return outer

def region(rect,state):
    x,y,r,b=rect
    cx=(x+r)/2;cy=(y+b)/2
    bars=shape(state)[1]
    if cy<min(z[1] for z in bars):return 1
    if cy>max(z[3] for z in bars):return 3
    return 4 if any(l<=cx<u and t<=cy<v for l,t,u,v in bars) else 2

def grid(year,n,aspect,seed,zones):
    rng=random.Random(seed)
    sizes=[rng.uniform(.94,1.06)*(r-x)*(b-y)*(1 if r-x==W else 2.5 if r-x<350 else 1.55) for x,y,r,b in zones]
    counts=[1]*len(zones)
    if n<len(zones):
        counts=[0]*len(zones)
        for i in sorted(range(len(zones)),key=lambda i:-sizes[i])[:n]:counts[i]=1
    hero={i for i,(x,y,r,b) in enumerate(zones) if r-x==round(W*.382)}
    for i in hero:sizes[i]=0
    for _ in range(n-sum(counts)):
        j=max(range(len(zones)),key=lambda i:sizes[i]/(counts[i]+.5))
        counts[j]+=1
    slots=[]; rows=[]
    for (x,y,r,b),k in zip(zones,counts):
        if not k:continue
        w,h=r-x,b-y
        nr=min(range(1,k+1),key=lambda a:abs(math.log(w*a*a/h/k/aspect))+rng.random()*.13)
        ns=[k//nr+(i<k%nr) for i in range(nr)]
        rng.shuffle(ns)
        for j,m in enumerate(ns):
            rows.append(list(range(len(slots),len(slots)+m)))
            for i in range(m):
                slots.append([x+w*i/m,y+h*j/nr,x+w*(i+1)/m,y+h*(j+1)/nr])
    return slots,rows

def arrange(state,meta,seed,old=None):
    if state.get('layout')==8:
        return colorwall.arrange(state,meta,seed,old)
    rng=random.Random(seed)
    paths=list(meta)
    n=len(paths)
    if not n:return []
    page=full_page(state,n)
    zones=[(0,0,W,H)] if page else zones_for(state)
    minimum=len(zones)
    factor=W/H/board.body_ratio(state)
    count=max(n,minimum,72) if state['repeat'] else n
    fixed={i:s for i,s in enumerate(old or []) if s['lock']}
    if fixed and len(old)==count:
        slots=[s['box'] for s in old];rows=[]
    else:
        fixed={}
        slots,rows=grid(state['year'],count,statistics.geometric_mean(v['r'] for v in meta.values())*factor,seed,zones)
    mode=state['mode']
    custom=mode==14 or state.get('layout')==4
    assigned={}
    if custom and not fixed and not page:
        buckets={}
        digit_groups=mode==14 and state.get('layout') in (1,2,3)
        if digit_groups:
            offset=0
            for i,d in enumerate(state['year']):
                length=len(geometry(d)[1])
                buckets[5+i]=zones[offset:offset+length]
                offset+=length
        else:
            for z in zones:buckets.setdefault(region(z,state),[]).append(z)
        if mode!=14:
            buckets={2:[z for z in zones if region(z,state)!=4],4:buckets[4]}
        tags=state.get('regions',{})
        needs={k:[] for k in buckets}
        for p in paths:
            key=tags.get(p,0)
            if mode!=14 and key in (1,3):key=2
            if key in needs:needs[key].append(p)
        counts={k:len(v) for k,v in needs.items()}
        weights={k:sum((r-x)*(b-y) for x,y,r,b in zs) for k,zs in buckets.items()}
        for _ in range(count-sum(counts.values())):
            k=max(counts,key=lambda k:weights[k]/(counts[k]+.5));counts[k]+=1
        slots=[]
        for k,sub in buckets.items():
            if not counts[k]:continue
            partial,_=grid(state['year'],counts[k],1.35,seed+k,sub)
            rng.shuffle(needs[k])
            for p in needs[k]:assigned[len(slots)]=p;slots.append(partial.pop())
            slots.extend(partial)
    pool=paths[:]
    for s in fixed.values():
        if s['p'] in pool:pool.remove(s['p'])
    while len(pool)<count-len(fixed):pool.extend(rng.sample(paths,min(n,count-len(fixed)-len(pool))))
    rng.shuffle(pool)
    result=[None]*count
    for i,s in fixed.items():result[i]=s
    order=[i for i in range(count) if i not in fixed]
    def ratio(i):
        x,y,r,b=slots[i];return (r-x)/(b-y)/factor
    def center(i):
        x,y,r,b=slots[i];return ((x+r)/2,(y+b)/2)
    if mode in (1,2,3,4,6):
        key='t' if mode<3 else 'l' if mode<5 else 'date'
        pool.sort(key=lambda p:meta[p][key],reverse=mode in (2,3))
        order.sort(key=lambda i:center(i)[::-1] if mode==6 else center(i))
    else:
        rng.shuffle(order)
        order.sort(key=lambda i:-abs(math.log(ratio(i)/1.24)))
    for i,p in assigned.items():
        result[i]=dict(p=p,box=slots[i],lock=False,edit=[1,.5,.5])
        pool.remove(p);order.remove(i)
    used=list(fixed)+list(assigned)
    for i in order:
        q=ratio(i)
        near=sorted(used,key=lambda j:math.dist(center(i),center(j)))[:4] if mode==0 or count>n else []
        def cost(j):
            p=pool[j];v=meta[p]
            a=abs(math.log(v['r']/q))
            score=a*.85+rng.random()*(.56 if mode==5 else .22)
            if mode in (1,2,3,4):score+=j*4/count
            for k in near:
                u=result[k]['p']
                if p==u:score+=4
                if mode==0:score+=.32*math.exp(-math.dist(v['c'],meta[u]['c'])/42)
            return score
        limit=min(len(pool),max(4,count//9)) if mode in (1,2,3,4) else len(pool)
        p=pool.pop(0 if mode==6 else min(range(limit),key=cost))
        result[i]=dict(p=p,box=slots[i],lock=False,edit=[1,.5,.5])
        used.append(i)
    if not fixed and not page:
        fit_zones(state,result,meta,rng)
    if 7<=mode<=12:
        def key(p):
            v=meta[p];dt=datetime.datetime.fromtimestamp(v['date'])
            rgb=[c/255 for c in v['color']]
            return [(dt.month-3)%12+dt.day/32,dt.month+dt.day/32,(dt.hour-5)%24+dt.minute/60,colorsys.rgb_to_hsv(*rgb)[0],-v['l'],v['t']][mode-7]
        def location(i):
            x,y=center_of(result[i]['box'])
            if mode==11:return math.hypot(x-.5,y-.5)
            if mode==12:return x+y*.7
            return x,y
        def center_of(rect):
            x,y,r,b=rect;return (x+r)/2/W,(y+b)/2/H
        groups={}
        for i,a in enumerate(result):
            if i not in fixed:groups.setdefault(region(a['box'],state)==4 if state.get('layout')==4 else 0,[]).append(i)
        for free in groups.values():
            photos=sorted([result[i]['p'] for i in free],key=key)
            for i,p in zip(sorted(free,key=location),photos):result[i]['p']=p
    if page and not fixed:
        if mode==14:
            result.sort(key=lambda a:state['regions'].get(a['p'],0) or 2)
        board.mosaic(result,meta,state)
        if mode in (1,2,3,4,6,7,8,9,10,11,12):
            # Keep the selected hero in place when sorting the other tiles.
            hero=next((a for a in result if a['p']==state.get('cover')),result[0]) if state.get('pattern')==2 else None
            free=[a for a in result if a is not hero]
            def order_key(a):
                p=a['p']
                if mode>=7:return key(p)
                return meta[p]['t' if mode<3 else 'l' if mode<5 else 'date']
            ordered=sorted(free,key=order_key,reverse=mode in (2,4))
            def position(a):
                l,t,r,b=a['box'];x=(l+r)/2/W;y=(t+b)/2/H
                if mode==6:return y,x
                if mode==11:return math.hypot(x-.5,y-.5)
                if mode==12:return x+.7*y
                return x,y
            photos=[a['p'] for a in ordered]
            for a,p in zip(sorted(free,key=position),photos):a['p']=p
        if mode==14:
            targets=sorted(result,key=lambda a:sum(a['box'][1::2]))
            photos=[a['p'] for a in result]
            for a,p in zip(targets,photos):a['p']=p
    return result

def fit_zones(state,plan,meta,rng):
    # Fill each opening with justified rows. Try columns too, especially for
    # vertical stacks. All photos share the same relative correction per zone.
    factor=W/H/board.body_ratio(state)
    zones=zones_for(state)
    groups=[[] for _ in zones]
    ratios=[meta[s['p']]['r'] for s in plan]
    for i,s in enumerate(plan):
        l,t,r,b=s['box']
        for j,(x,y,u,v) in enumerate(zones):
            if x<=(l+r)/2<u and y<=(t+b)/2<v:
                groups[j].append(i);break
    gap=state['gap']
    limit=min(20,max(0,state['stretch']))*.01
    mode=state['mode']
    sorted_mode=mode in (1,2,3,4)
    def color_key(i):
        v=meta[plan[i]['p']]['t' if mode<3 else 'l']
        return -v if mode in (2,3) else v
    def evaluate(j,ids,apply=False):
        if not ids:return 0
        if sorted_mode:ids.sort(key=color_key)
        x,y,r,b=zones[j];w=r-x;h=(b-y)*factor;n=len(ids)
        best=float('inf')
        for flip in (False,True):
            if mode==6 and flip and n>1:continue
            if sorted_mode and not flip and n>1 and w==W:continue
            wide,high=(h,w) if flip else (w,h)
            values=[1/ratios[i] if flip else ratios[i] for i in ids]
            ideal=math.sqrt(sum(values)*high/wide)
            base=min(n,max(1,round(ideal)))
            for nr in range(max(1,base-1),min(n,base+1)+1):
                if high<=nr*gap:continue
                bands=[];natural=0
                for k in range(nr):
                    a=round(k*n/nr);z=round((k+1)*n/nr)
                    span=wide-(z-a)*gap
                    if span<=0:break
                    depth=span/sum(values[a:z])
                    natural+=depth
                    bands.append((a,z,depth))
                if len(bands)!=nr:continue
                scale=(high-nr*gap)/natural
                ratio=scale if flip else 1/scale
                used=min(1+limit,max(1-limit,ratio))
                loss=1-min(used/ratio,ratio/used)
                score=loss+(.018 if sorted_mode and not flip and nr>1 else 0)+.035*abs(math.log(ratio))+.058*sum(abs(d*nr/natural-1) for _,_,d in bands)/nr
                if score<best:
                    best=score;choice=(flip,bands,scale,values)
        if apply and math.isfinite(best):
            flip,bands,scale,values=choice
            v=0
            for a,z,depth in bands:
                u=0;bottom=v+depth*scale+gap
                for pos in range(a,z):
                    end=u+depth*values[pos]+gap
                    plan[ids[pos]]['box']=([x+v,y+u/factor,x+bottom,y+end/factor] if flip else [x+u,y+v/factor,x+end,y+bottom/factor])
                    u=end
                v=bottom
        return best*w*h
    # Exchange photos or move them between openings to reduce padding.
    # Keep chronological order intact and restrict color moves to neighbors.
    active=[j for j,g in enumerate(groups) if g]
    origins=[(s['box'][0]+s['box'][2])/2 for s in plan]
    def nearby(i,j):
        x,y,r,b=zones[j]
        return x-W*.145<=origins[i]<=r+W*.145
    if mode not in (6,14) and state.get("layout")!=4 and len(plan)<=400 and len(active)>1:
        costs=[evaluate(j,g) for j,g in enumerate(groups)]
        for _ in range(min(1150,16*len(plan))):
            a,b=rng.sample(active,2)
            g,h=groups[a][:],groups[b][:]
            i=rng.randrange(len(g));k=rng.randrange(len(h))
            if mode==13 and any(zones[j][2]-zones[j][0]==round(W*.382) for j in (a,b)):continue
            if sorted_mode and not nearby(g[i],b):continue
            if len(g)>1 and rng.random()<.48:
                h.insert(k,g.pop(i))
            else:
                if sorted_mode and not nearby(h[k],a):continue
                if ratios[g[i]]==ratios[h[k]]:continue
                g[i],h[k]=h[k],g[i]
            ca=evaluate(a,g);cb=evaluate(b,h)
            if ca+cb+1<costs[a]+costs[b]:
                groups[a],groups[b]=g,h;costs[a],costs[b]=ca,cb
    for j,ids in enumerate(groups):
        if mode in (1,2,3,4):
            ids.sort(key=lambda i:meta[plan[i]['p']]['t' if mode<3 else 'l'],reverse=mode in (2,3))
        evaluate(j,ids,True)

def edge_fill(photo,w,h,x,y):
    # Extend edge colors only, without copying any subjects into the margins.
    from PIL import ImageFilter
    tw,th=photo.size
    out=Image.new('RGB',(w,h))
    sw=min(tw,max(1,tw//35));sh=min(th,max(1,th//35))
    if x or x+tw<w:
        for left,right,src in ((0,x,0),(x+tw,w,tw-sw)):
            if right<=left:continue
            strip=photo.crop((src,0,src+sw,th)).resize((1,min(th,40)),Image.Resampling.BOX)
            strip=strip.filter(ImageFilter.GaussianBlur(1.6))
            out.paste(strip.resize((right-left,th)),(left,y))
    out.paste(photo,(x,y))
    for top,bottom,src in ((0,y,y),(y+th,h,y+th-sh)):
        if bottom<=top:continue
        strip=out.crop((0,src,w,src+sh)).resize((min(w,40),1),Image.Resampling.BOX)
        strip=strip.filter(ImageFilter.GaussianBlur(1.6))
        out.paste(strip.resize((w,bottom-top)),(0,top))
    return out

def tile(im,w,h,edit,stretch,bg='#ffffff',extend=True):
    # Always resample the entire source. Legacy projects can contain zoom > 1.
    z,fx,fy=[max(0,min(1,v)) for v in edit]
    z=max(.5,z)
    ratio=im.width/im.height
    bound=min(20,max(0,stretch))/100
    target=max(ratio*(1-bound),min(ratio*(1+bound),w/h))
    if ratio>1:target=max(1,target)
    if ratio<1:target=min(1,target)
    tw=max(1,min(w,round(z*min(w,h*target))))
    th=max(1,min(h,round(z*min(h,w/target))))
    photo=im.resize((tw,th),Image.Resampling.LANCZOS)
    if (tw,th)==(w,h):return photo
    if extend:return edge_fill(photo,w,h,round((w-tw)*fx),round((h-th)*fy))
    out=Image.new('RGB',(w,h),bg)
    out.paste(photo,(round((w-tw)*fx),round((h-th)*fy)))
    return out


def render(state,plan,meta,width=1650,full=False):
    if state.get('layout')==8:
        return colorwall.render(state,plan,meta,width,full)
    height=board.body_height(state,width)
    out=Image.new('RGB',(width,height),state['bg'] if plan else '#363b44')
    layout=state.get('layout',0)
    extend=state.get('extend',True)
    if extend and plan and not full_page(state,len(plan)) and (len(plan)<len(zones_for(state))+6 or state['mode']==14 or layout==4):
        colors=[tuple(round(c*.64) for c in meta[a['p']]['c']) for a in sorted(plan,key=lambda a:a['box'][0])]
        wash=Image.new('RGB',(len(colors),1));wash.putdata(colors)
        out=wash.resize((width,height),Image.Resampling.BILINEAR)
    if layout in (1,2,3):
        if layout==1:out=Image.new('RGB',out.size,state['bg'])
        if layout==2:out=ramp(state['colors'],width,height,state.get('direction',0))
        if layout==3 and plan:
            src=state.get('cover') or plan[0]['p']
            cover=read(src,width if full else min(1080,width))
            out=tile(cover,width,height,[1,.5,.5],0,state['bg'],True)
            out=ImageEnhance.Brightness(out).enhance(.54)
            out=out.filter(ImageFilter.GaussianBlur(max(1,width//400)))
    gap=round(width*state['gap']/W)
    def box(rect):
        return [round(v*(height/H if i%2 else width/W)) for i,v in enumerate(rect)]
    for s in plan:
        x,y,r,b=box(s['box'])
        pad=max(0,min(gap,r-x-1,b-y-1))
        x+=pad//2;y+=pad//2;r-=(pad+1)//2;b-=(pad+1)//2
        if r<=x or b<=y:continue
        p=s['p']
        if full:
            if os.stat(p).st_mtime_ns!=meta[p]['m']:raise ValueError('原图已更改，请重新导入 '+p)
            im=read(p,round(max(r-x,b-y)*1.35))
        else:im=thumb(p,meta[p]['m'])
        im=tone(im,state.get('tone',0),state.get('strength',55))
        if layout==5 and region(s['box'],state)!=4:im=ImageOps.grayscale(im).convert('RGB')
        out.paste(tile(im,r-x,b-y,s['edit'],state['stretch'],state['bg'],extend),(x,y))
    if layout in (4,5) or (layout in (1,2,3) and plan and len(plan)<len(shape(state)[1])):
        mask=Image.new('L',out.size);draw=ImageDraw.Draw(mask)
        for rect in shape(state)[1]:
            x,y,r,b=box(rect)
            if x<r and y<b:draw.rectangle((x,y,r-1,b-1),255)
        shade=ImageChops.invert(mask).point(lambda v:int(v*(.47 if layout==4 else .21)))
        out.paste('#08111d',(0,0,width,height),shade)
        # A narrow outside contour keeps the digits readable across similar subjects.
        k=max(1,round(width/480))
        edge=Image.new('L',out.size)
        for dx,dy in [(k,0),(-k,0),(0,k),(0,-k)]:
            edge=ImageChops.lighter(edge,ImageChops.offset(mask,dx,dy))
        edge=ImageChops.subtract(edge,mask).point(lambda v:int(v*.86))
        out.paste('#ffffff',(0,0,width,height),edge)
    if not state.get('_hide'):
        apply_layers(out,text_layers(out,state,[box(rect) for rect in shape(state)[1]],height))
    return add_footer(out,state,meta)
