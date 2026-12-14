from wall import *
from fractions import Fraction
import numpy as np
import av

def soundtrack(path,duration):
    if not path:return None,[]
    blocks=[];length=0
    res=av.AudioResampler(format='fltp',layout='stereo',rate=48000)
    with av.open(path) as source:
        for f in source.decode(audio=0):
            for chunk in res.resample(f):
                blocks.append(chunk.to_ndarray());length+=chunk.samples
            if length>=duration*48000:break
    if not blocks:raise ValueError('未找到音频')
    audio=np.concatenate(blocks,axis=1)
    audio=np.tile(audio,(1,math.ceil(duration*48000/audio.shape[1])))[:,:duration*48000]
    audio[:,-24000:]*=np.linspace(1,0,24000)
    power=np.mean(audio.reshape(2,-1,960)**2,axis=(0,2))
    events=np.maximum(0,np.diff(power,prepend=0))
    beats=[]
    for i in np.argsort(-events):
        if events[i]<1e-7:break
        if all(abs(i-b)>10 for b in beats):beats.append(i)
        if len(beats)>=duration*3:break
    return audio,sorted(i/50/duration for i in beats if i<duration*42)

def frame_source(state,plan,meta,width,height,beats,full):
    mode=state['animation']
    long=max(width,height)
    w=min(width,round(height*W/H))
    pic=render(state,plan,meta,w,full)
    if pic.height>height:
        w=round(w*height/pic.height);pic=render(state,plan,meta,w,full)
    h=round(w*H/W)
    ox=(width-w)//2;oy=(height-pic.height)//2
    bg=ImageOps.fit(pic.resize((90,50)).filter(ImageFilter.GaussianBlur(7)),(width,height))
    bg=ImageEnhance.Brightness(bg).enhance(.45)
    complete=bg.copy();complete.paste(pic,(ox,oy))
    def box(s):
        x,y,r,b=s['box'];return (round(x*w/W),round(y*h/H),round(r*w/W),round(b*h/H))
    if mode==1 and state.get('shuffleReveal',True):
        groups=[[] for _ in range(4)]
        for cell in plan:
            x,y,r,b=cell['box']
            groups[int(x+r>=W)+2*int(y+b>=H)].append(cell)
        for group in groups:random.shuffle(group)
        items=[]
        while any(groups):
            random.shuffle(groups)
            items.extend(group.pop() for group in groups if group)
    else:
        items=sorted(plan,key=lambda s:meta[s['p']]['date'] if mode==1 else sum(box(s)[:2]))
    tiles=[(box(s),pic.crop(box(s))) for s in items]
    base=pic.copy()
    for rect,_ in tiles:base.paste('#14171d',rect)
    if mode==5:mono=ImageOps.grayscale(pic).convert('RGB')
    if mode==2:
        hidden=pic.copy()
        if not state.get('layout'):
            fill=dict(state,layout=1,footer=False)
            inner=arrange(fill,{p:meta[p] for p in state['paths']},2026)
            mosaic=render(fill,inner,meta,w,full)
        for l,t,r,b in geometry(state['year'],state.get('sides',4))[1]:
            if state.get('layout') in (1,2,3):hidden.paste(state['bg'],(round(l*w/W),round(t*h/H),round(r*w/W),round(b*h/H)))
            elif not state.get('layout'):
                area=(round(l*w/W),round(t*h/H),round(r*w/W),round(b*h/H))
                hidden.paste(mosaic.crop(area),area)
            else:hidden.paste('#15181f',(round(l*w/W),round(t*h/H),round(r*w/W),round(b*h/H)))
    if mode==7:
        nxt=dict(state,year=str(int(state['year'])%9999+1).zfill(4))
        other=render(nxt,arrange(nxt,{p:meta[p] for p in state['paths']},26),meta,w,full)
    if mode==3:
        hero=max(tiles,key=lambda item:item[1].width*item[1].height)[0]
        cx=ox+(hero[0]+hero[2])*.5;cy=oy+(hero[1]+hero[3])*.5
    def ease(t):
        t=min(1,max(0,t));return t*t*(3-2*t)
    def frame(t):
        if mode==3:
            u=ease(t/.88);z=1+4*(1-u)**2
            x=(cx*(1-u)+width/2*u);y=(cy*(1-u)+height/2*u)
            x=min(width-width/(2*z),max(width/(2*z),x));y=min(height-height/(2*z),max(height/(2*z),y))
            return complete.transform(complete.size,Image.Transform.AFFINE,(1/z,0,x-width/(2*z),0,1/z,y-height/(2*z)),Image.Resampling.BICUBIC)
        if mode==7:local=Image.blend(pic,other,ease((t-.33)*3))
        elif t>=.98:return complete
        elif mode==5:local=Image.blend(mono,pic,ease(t/.86))
        elif mode==2:local=Image.blend(hidden,pic,ease((t-.12)/.66))
        else:
            local=base.copy()
            for j,((x,y,r,b),tile) in enumerate(tiles):
                index=j/len(tiles)
                start=beats[min(int(index*len(beats)),len(beats)-1)] if mode==6 and beats else index*.72
                u=ease((t-start)/(.13 if mode==6 else .24))
                if u<=0:continue
                if u<1:
                    if mode==0:
                        angle=j*2.4
                        x+=round((1-u)*w*math.cos(angle));y+=round((1-u)*h*math.sin(angle))
                    elif mode==4:
                        a=max(1,round(tile.width*math.sin(u*math.pi/2)))
                        x+=(tile.width-a)//2;tile=tile.resize((a,tile.height))
                    else:tile=Image.blend(base.crop((x,y,r,b)),tile,u)
                local.paste(tile,(x,y))
        out=bg.copy();out.paste(local,(ox,oy));return out
    return frame

def encode(state,plan,meta,path,progress=None):
    duration=state['seconds'];fps=24
    w,h=[(1280,720),(1920,1080),(3840,2160)][state['quality']]
    if state['portrait']:w,h=h,w
    audio,beats=soundtrack(state.get('music'),duration)
    make=frame_source(state,plan,meta,w,h,beats,True)
    temp=Path(str(path)+'.part')
    try:
        with av.open(str(temp),'w',format='mp4') as file:
            vs=file.add_stream('libx264',rate=fps);vs.width=w;vs.height=h;vs.pix_fmt='yuv420p'
            vs.options={'crf':'17','preset':'veryfast','threads':'6'}
            if audio is not None:
                stream=file.add_stream('aac',rate=48000);stream.layout='stereo';stream.bit_rate=192000
                pos=0
            for i in range(duration*fps):
                f=av.VideoFrame.from_image(make(i/(duration*fps-1)));f.pts=i
                for packet in vs.encode(f):file.mux(packet)
                if audio is not None:
                    while pos<(i+1)*48000//fps:
                        a=av.AudioFrame.from_ndarray(np.ascontiguousarray(audio[:,pos:pos+1024]),format='fltp',layout='stereo')
                        a.sample_rate=48000;a.pts=pos;a.time_base=Fraction(1,48000);pos+=a.samples
                        for packet in stream.encode(a):file.mux(packet)
                if progress:progress(round(100*(i+1)/(duration*fps)))
            for packet in vs.encode():file.mux(packet)
            if audio is not None:
                for packet in stream.encode():file.mux(packet)
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)
    return path
