"""Regression checks for template coverage, new aspect ratios and animations."""
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
from main import fresh
from wall import W,H,board,arrange,shape,info,render,full_page
from motion import frame_source, video_size

def run(folder):
    meta={}
    for i in range(64):
        path=str(Path(folder)/f'{i}.png')
        Image.new('RGB',[(120,80),(60,80),(90,90)][i%3],(60,70+i,120)).save(path)
        meta[path]=info(path)
    for n in [1,2,5,11,24,64]:
        data=dict(list(meta.items())[:n])
        for k in range(8):
            for pattern in range(3):
                s=dict(fresh(),canvas=k,cw=2,ch=5,pattern=pattern,paths=list(data),cover=next(iter(data)),
                       adaptive=board.auto_aspect([m['r'] for m in data.values()]),lines=k%3,year='2027')
                plan=arrange(s,data,k)
                assert len(plan)==n and {p['p'] for p in plan}==set(data)
                zones=[p['box'] for p in plan]
                if not full_page(s,n):zones+=shape(s)[1]
                assert abs(sum((r-l)*(b-t) for l,t,r,b in zones)-W*H)<1
                for i,(l,t,r,b) in enumerate(zones):
                    assert -.001<=l<r<=W+.001 and -.001<=t<b<=H+.001
                    for x,y,u,v in zones[:i]:
                        assert min(u,r)-max(l,x)<.001 or min(v,b)-max(t,y)<.001
                im=render(s,plan,data,board.preview_width(s,480))
                assert im.height==round(im.width/board.aspect(s))
                if n>1 and pattern==2:
                    hero=next(a['box'] for a in plan if a['p']==s['cover'])
                    assert (hero[2]-hero[0])*(hero[3]-hero[1])>.28*W*H
    print('144 canvas checks passed')
    for layout in range(8):
        s.update(layout=layout,pattern=0,canvas=3,dx=20,dy=-25,lines=1,size=75,style=11,stroke=2)
        plan=arrange(s,data,17)
        for mode in range(8,14):
            s['animation']=mode
            w,h=video_size(s,True)
            frame=frame_source(s,plan,data,w,h,[],False)
            assert frame(.4).size==(w,h)
            assert frame(1).tobytes()==render(s,plan,data,w).tobytes()
    print('48 animation checks passed')

if __name__=='__main__':
    with TemporaryDirectory() as folder:run(folder)
