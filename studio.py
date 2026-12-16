from PIL import Image, ImageOps, ImageFilter, ImageDraw, ImageFont, ImageChops,ImageEnhance
from collections import Counter
from pathlib import Path
from functools import lru_cache
import math,os,colorsys,datetime,json,random
styles=['原始渐变','磨砂玻璃','液态玻璃','金属银','香槟金','玫瑰金','霓虹灯','立体浮雕','胶片颗粒','透明镂空','极光','纯色']
layouts=['数字外拼图','数字内 · 纯色底','数字内 · 渐变底','数字内 · 主照片','内外双拼图','内彩外黑白','满版拼图 · 叠加年份','满版拼图 · 无文字']
tones=['原图','电影感','日系清新','复古胶片','黑金夜景','低饱和','冷调蓝灰']
animations=['照片汇聚','时间回溯','数字揭晓','镜头拉远','多米诺翻转','色彩点亮','音乐卡点','年份跨越','渐显','飞入','翻转','缩放','波浪','旋入']
options=dict(canvas=0,cw=3,ch=2,adaptive=6938/3800,pattern=0,lines=0,size=100,dx=0,dy=0,
             solid='#94efcf',stroke=0,ink='#ffffff',follow=True,sides=8,shuffleReveal=True,style=0,direction=0,layout=0,tone=0,strength=55,footer=False,caption='',cover='',regions={},music='',animation=0,seconds=8,portrait=False,quality=1)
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
def surface(out,state,rects):
    rects=[(x,y,r,b) for x,y,r,b in rects if r>x and b>y]
    if not rects:return out
    w,h=out.size
    left=min(r[0] for r in rects);top=min(r[1] for r in rects)
    right=max(r[2] for r in rects);bottom=max(r[3] for r in rects)
    size=(right-left,bottom-top)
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
        out.paste('#090c14' if style==7 else colors[1],(0,0,w,h),shadow.filter(ImageFilter.GaussianBlur(radius*(2 if style==7 else 6))))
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
        draw=ImageDraw.Draw(out)
        for x,y,r,b in rects:
            draw.rectangle((x-pen,y-pen,r+pen-1,b+pen-1),fill=state['ink'])
    out.paste(grad,(left,top),mask)
    return out
