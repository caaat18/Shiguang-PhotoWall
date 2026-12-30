from PIL import Image, ImageOps, ImageFilter, ImageDraw, ImageFont, ImageChops,ImageEnhance
from collections import Counter
from contextlib import contextmanager
from tempfile import NamedTemporaryFile
from pathlib import Path
from functools import lru_cache
import math,os,colorsys,datetime,json,random
styles=['原始渐变','磨砂玻璃','液态玻璃','金属银','香槟金','玫瑰金','霓虹灯','立体浮雕','胶片颗粒','透明镂空','极光','纯色']
layouts=['数字外拼图','数字内 · 纯色底','数字内 · 渐变底','数字内 · 主照片','内外双拼图','内彩外黑白','满版拼图 · 叠加年份','满版拼图 · 无文字','色阶九宫格 · 叠加年份']
tones=['原图','电影感','日系清新','复古胶片','黑金夜景','低饱和','冷调蓝灰']
animations=['照片汇聚','时间回溯','数字揭晓','镜头拉远','多米诺翻转','色彩点亮','音乐卡点','年份跨越','渐显','飞入','翻转','缩放','波浪','旋入']
fonts=['模板数字','黑体','宋体','楷体','仿宋','等宽','本地字体…','马善政书法','站酷快乐','龙藏手写']
options=dict(title='',titleFont=0,titleFontPath='',opacity=100,signature='',signEnabled=False,
             signFont=1,signFontPath='',signOpacity=100,signSize=5,signX=0,signY=0,signFill=0,
             signColor='#ffffff',signEnd='#94efcf',verticalMargin=-1,topMargin=-1,
             canvas=0,cw=3,ch=2,adaptive=6938/3800,pattern=0,lines=0,size=100,dx=0,dy=0,
             solid='#94efcf',stroke=0,ink='#ffffff',follow=True,sides=8,shuffleReveal=True,style=0,direction=0,layout=0,tone=0,strength=55,footer=False,caption='',cover='',regions={},music='',animation=0,seconds=8,portrait=False,quality=1)
@contextmanager
def pending_export(path):
    # Keep the previous output intact until all frames and file buffers are written.
    target=Path(path)
    with NamedTemporaryFile(dir=target.parent,prefix='sg-',suffix='.part',delete=False) as f:
        tmp=Path(f.name)
    try:
        yield tmp
        if tmp.stat().st_size<1:raise OSError('没有生成文件')
        tmp.replace(target)
    finally:
        try:tmp.unlink(missing_ok=True)
        except OSError:pass

def exifdetails(ex):
    data={}
    try:
        fields=ex.get_ifd(34665)
        data['camera']=str(ex.get(272,'')).strip()
        data['lens']=str(fields.get(42036,'')).strip()
        if fields.get(37386):data['mm']=f"{float(fields[37386]):g} mm"
        gps=ex.get_ifd(34853)
        if gps:
            def coord(a,b):
                d,m,s=map(float,gps[a])
                return (d+m/60+s/3600)*(-1 if gps[b] in ('W','S') else 1)
            data['gps']=(coord(2,1),coord(4,3))
    except Exception:pass
    return data
@lru_cache(1)
def cities():
    return json.loads(Path(__file__).with_name('cities.json').read_text(encoding='utf8'))
@lru_cache(2048)
def city(gps):
    lat,lon=gps
    cos=math.cos(math.radians(lat))
    d,name=min((((x-lat)**2+((y-lon)*cos)**2,n) for x,y,n in cities()),default=(1,''))
    return name if d<.25 else ''
def summary(data):
    data=list(data)
    dates=[datetime.datetime.fromtimestamp(a['date']) for a in data if a.get('taken')]
    places=sorted(set(filter(None,(city(a['gps']) for a in data if 'gps' in a))))
    def popular(k):
        c=Counter(a[k] for a in data if a.get(k))
        return '、'.join(x for x,_ in c.most_common(3)) or '—'
    return [('照片',str(len(data))),('拍摄日期',f'{min(dates):%Y.%m.%d} – {max(dates):%Y.%m.%d}' if dates else '—'),('月份',str(len(set(d.month for d in dates))) if dates else '—'),('城市估算',str(len(places)) if places else '—'),('最近城市','、'.join(places) or '—'),('常用相机',popular('camera')),('常用镜头',popular('lens')),('常用焦段',popular('mm'))]
def add_footer(im,state,meta):
    if not state.get('footer'):return im
    w,h=im.size;bar=round(w*.068)
    out=Image.new('RGB',(w,h+bar),'#14161c');out.paste(im)
    draw=ImageDraw.Draw(out)
    data=[meta[p] for p in state['paths']]
    stats=summary(data)
    title=state.get('caption') or state['year']+'   /   MY YEAR IN PHOTOS'
    desc='    ·    '.join(a+' '+v for a,v in stats[:4] if v!='—')
    fontpath=os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts','msyh.ttc')
    for text,x,limit,col,size in [(title,.024,.455,'white',.019),(desc,.505,.39,'#d4d7df',.013)]:
        font=ImageFont.truetype(fontpath,max(5,round(size*w)))
        if font.getlength(text)>limit*w:font=ImageFont.truetype(fontpath,max(4,int(font.size*limit*w/font.getlength(text))))
        draw.text((round(x*w),h+bar//2),text,font=font,anchor='lm',fill=col)
    for i,c in enumerate(sorted(data,key=lambda a:a['t'])[::max(1,len(data)//4)][:4]):
        x=round((.91+i*.018)*w);y=h+bar//2;r=max(1,round(.007*w))
        draw.ellipse((x-r,y-r,x+r,y+r),fill=tuple(map(round,c['color'])))
    return out
def tone(im,k,power):
    if not k or not power:return im
    if k==5:other=ImageEnhance.Color(im).enhance(.25)
    elif k==4:other=ImageOps.colorize(ImageOps.grayscale(im),'#07090e','#ffe6a4','#926128')
    else:
        params={1:(1.16,(-9,1,10),.77),2:(.88,(38,42,40),.78),3:(.9,(36,22,6),.72),6:(.97,(-7,9,28),.53)}
        gain,bias,sat=params[k]
        other=ImageEnhance.Color(im).enhance(sat).point([round(v*gain+b) for b in bias for v in range(256)])
    return Image.blend(im,other,power/100)
def ramp(colors,w,h,horizontal):
    from PIL.ImageColor import getrgb
    colors=[getrgb(c) if isinstance(c,str) else c for c in colors]
    n=w if horizontal else h
    strip=Image.new('RGB',(n,1) if horizontal else (1,n))
    pixels=[]
    for i in range(n):
        f=(len(colors)-1)*i/max(1,n-1);j=min(len(colors)-2,int(f))
        pixels.append(tuple(round(a+(b-a)*(f-j)) for a,b in zip(colors[j],colors[j+1])))
    strip.putdata(pixels)
    return strip.resize((w,h),Image.Resampling.NEAREST)
def font_source(state,prefix):
    k=state.get(prefix+'Font',1)
    if k==6:
        p=state.get(prefix+'FontPath','')
        if p and Path(p).suffix.lower() in ('.ttf','.otf','.ttc'):return p
    if k in (7,8,9):
        return str(Path(__file__).with_name('fonts')/('brush.ttf','happy.ttf','pen.ttf')[k-7])
    root=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    name=['msyhbd.ttc','msyhbd.ttc','simsun.ttc','simkai.ttf','simfang.ttf','simhei.ttf'][k if k<6 else 1]
    return str(root/name)

def font_face(state,prefix,px):
    path=font_source(state,prefix)
    try:return ImageFont.truetype(path,px)
    except OSError:
        try:return ImageFont.truetype(font_source({},prefix),px)
        except OSError:return ImageFont.truetype(str(Path(__file__).with_name('fonts')/'happy.ttf'),px)

def lettering(state,prefix,text,lines,max_w,max_h,exact_w=False,exact_h=False):
    """Measure ink bounds including calligraphic overhangs and fit to the canvas."""
    text=text.strip()
    chunks=[text]
    if lines==1 and len(text)>1:
        mid=(len(text)+1)//2
        chunks=[text[:mid].strip(),text[mid:].strip()]
    if lines==2:chunks=[c for c in text if not c.isspace()]
    chunks=[line for line in chunks if line]
    def metrics(px):
        f=font_face(state,prefix,px)
        boxes=[f.getbbox(line) for line in chunks]
        gap=round(px*(.08 if lines==2 else .14))
        return f,boxes,gap,max(1,max(b[2]-b[0] for b in boxes)),max(1,sum(b[3]-b[1] for b in boxes)+(len(boxes)-1)*gap)
    _,_,_,w,h=metrics(128)
    # Bound raster memory even when the user stretches a single character.
    px=max(4,min(4096,round(128*min(max_w/w,max_h/h))))
    f,boxes,gap,w,h=metrics(px)
    mask=Image.new('L',(w,h));draw=ImageDraw.Draw(mask)
    y=0
    for line,(l,t,r,b) in zip(chunks,boxes):
        draw.text(((w-r+l)//2-l,y-t),line,font=f,fill=255)
        y+=b-t+gap
    size=(max_w if exact_w else min(w,max_w),max_h if exact_h else min(h,max_h))
    return mask if mask.size==size else mask.resize(size,Image.Resampling.LANCZOS)

def apply_layers(out,layers):
    for color,pos,alpha in layers:
        out.paste(color,pos,alpha)
    return out

def text_layers(out,state,rects,height):
    """Build masks once and reuse them above each animation frame."""
    layers=[];layout=state.get('layout',0)
    if layout==7 or not rects:return layers
    w=out.width;h=height;short=min(w,h)
    left,top=min(r[0] for r in rects),min(r[1] for r in rects)
    right,bottom=max(r[2] for r in rects),max(r[3] for r in rects)
    if layout in (0,6,8):
        ink=None
        if layout==6 and state.get('titleFont'):
            lines=state['lines'];size=state['size']/100
            xmargin=state.get('verticalMargin',-1) if lines else -1
            ymargin=state.get('topMargin',-1) if lines else -1
            wide=1-xmargin/50 if xmargin>=0 else min(.96,(.44 if lines==2 else 1-state['sides']/50)*size)
            tall=1-ymargin/50 if ymargin>=0 else min(.95,(.38,.68,.84)[lines]*size)
            ink=lettering(state,'title',state['title'].strip() or state['year'],lines,
                          max(1,round(w*wide)),max(1,round(h*tall)))
            left=round((w-ink.width)*(.5+state['dx']/200))
            top=round((h-ink.height)*(.5+state['dy']/200))
            right=left+ink.width;bottom=top+ink.height
            rects=[(left,top,right,bottom)]
        if state.get('opacity',100)>0:
            material(out,state,rects,layers,ink)
    sign=state.get('signature','').strip()
    if sign and state.get('signEnabled') and state.get('signOpacity',100)>0:
        mask=lettering(state,'sign',sign,0,max(1,round(w*.94)),max(1,round(short*state['signSize']/100)),exact_h=False)
        sw,sh=mask.size
        x=round((left+right-sw)/2+(w-sw)*state['signX']/200)
        base=bottom+round(.025*short)
        y=round(base+h*state['signY']/100)
        pos=(max(0,min(w-sw,x)),max(0,min(h-sh,y)))
        fill=state['signColor']
        if state['signFill']:fill=ramp([fill,state['signEnd']],sw,sh,state['signFill']==1)
        if state['signOpacity']!=100:mask=mask.point(lambda v:round(v*state['signOpacity']/100))
        layers.append((fill,pos,mask))
    return layers

def material(out,state,rects,layers,ink=None):
    def layer(fill,pos,mask):
        alpha=state.get('opacity',100)
        if alpha!=100:mask=mask.point(lambda v:round(v*alpha/100))
        layers.append((fill,pos,mask))
    rects=[(x,y,r,b) for x,y,r,b in rects if r>x and b>y]
    if not rects:return out
    w,h=out.size
    left=min(r[0] for r in rects);top=min(r[1] for r in rects)
    right=max(r[2] for r in rects);bottom=max(r[3] for r in rects)
    size=(right-left,bottom-top)
    mask=ink
    if mask is None:
        mask=Image.new('L',size);d=ImageDraw.Draw(mask)
        for x,y,r,b in rects:d.rectangle((x-left,y-top,r-left-1,b-top-1),255)
    style=state.get('style',0);horizontal=state.get('direction',0)
    colors=state['colors']
    if colors==['#fb7099','#ffaa7e','#fedc46']:colors=['#fb7099','#fd8c8d','#ffaa7e','#ffc566','#fedc46']
    if style in (3,4,5):
        dark,mid,light=[('#3c4656','#a7b4c5','#ffffff'),('#82551f','#dda856','#fff9d6'),('#813e3d','#de9996','#fff0e6')][style-3]
        colors=[dark,mid,light,mid,dark,mid,light,mid]
    grad=Image.new('RGB',size,state['solid']) if style==11 else ramp(colors,*size,horizontal)
    radius=max(1,w//300)
    if style in (1,2,9):
        # Diffuse colors from adjacent photographs into the glass.
        field=out.resize((160,88)).filter(ImageFilter.GaussianBlur(6)).resize(out.size)
        field=field.crop((left,top,right,bottom))
        grad=Image.blend(field,grad,{1:.58,2:.39,9:.21}[style])
        if style==2:
            shine=ramp(['#ffffff','#667998','#ffffff','#344268','#ffffff'],*size,not horizontal)
            grad=Image.blend(grad,shine,.26)
    if style==10:
        import numpy as np
        sw,sh=720,280
        a=np.linspace(0,1,sw)[None,:];b=np.linspace(0,1,sh)[:,None]
        t=(a if horizontal else b)+.21*np.sin(9*a+4*b)+.09*np.cos(14*b-4*a)
        pix=np.asarray(ramp(colors,512,1,True))[0]
        grad=Image.fromarray(pix[(511*np.clip(t,0,1)).astype(int)]).resize(size)
    if style==8:
        import numpy as np
        noise=np.random.default_rng(26).normal(128,22,(min(size[1],1200),min(size[0],3000))).clip(0,255).astype('uint8')
        grad=ImageChops.add(grad,Image.fromarray(noise).resize(size).convert('RGB'),offset=-128)
    if style in (6,7):
        shadow=Image.new('L',(w,h))
        offset=radius*3 if style==7 else 0
        shadow.paste(mask,(left+offset,top+offset))
        glow=shadow.filter(ImageFilter.GaussianBlur(radius*(2 if style==7 else 6)))
        layer('#090c14' if style==7 else colors[1],(0,0),glow)
        if style==6:grad=Image.blend(grad,Image.new('RGB',size,'#10101b'),.76)
    if style in (1,2,6,7,9):
        padded=ImageOps.expand(mask,radius*4,0)
        blur=padded.filter(ImageFilter.GaussianBlur(radius*(2.8 if style==2 else 1)))
        off=radius*4
        def sample(t):return blur.crop((off+t,off+t,off+t+size[0],off+t+size[1]))
        if style in (2,7):grad.paste('#111630',(0,0,*size),ImageChops.subtract(mask,sample(radius)))
        grad.paste('#ffffff',(0,0,*size),ImageChops.subtract(mask,sample(-radius)).point(lambda x:min(255,x*2)))
    if state.get('stroke'):
        pen=max(1,round(w*state['stroke']/1000))
        padded=ImageOps.expand(mask,pen)
        if ink is None:
            stroke=Image.new('L',padded.size);draw=ImageDraw.Draw(stroke)
            for x,y,r,b in rects:
                draw.rectangle((x-left,y-top,r-left+2*pen-1,b-top+2*pen-1),fill=255)
        else:
            # Downsample before dilation to avoid enormous MaxFilter kernels at 8K.
            factor=max(1,math.ceil(pen/4))
            small=padded.resize(tuple(max(1,round(n/factor)) for n in padded.size),Image.Resampling.BOX)
            stroke=small.filter(ImageFilter.MaxFilter(2*round(pen/factor)+1)).resize(padded.size,Image.Resampling.BILINEAR)
        layer(state['ink'],(left-pen,top-pen),ImageChops.subtract(stroke,padded))
    layer(grad,(left,top),mask)
