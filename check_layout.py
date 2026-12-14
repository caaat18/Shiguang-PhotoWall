from wall import *
from tempfile import TemporaryDirectory
from pathlib import Path
with TemporaryDirectory() as td:
    meta={}
    for i in range(80):
        w,h=[(480,270),(320,480),(640,160),(480,320),(360,360)][i%5]
        im=Image.new('RGB',(w,h),'#222222')
        d=ImageDraw.Draw(im)
        for x,y,c in [(0,0,'red'),(w-30,0,'lime'),(0,h-30,'blue'),(w-30,h-30,'yellow')]:
            d.rectangle((x,y,x+29,y+29),fill=c)
        p=str(Path(td)/f'{i}.png')
        im.save(p);meta[p]=info(p)
        if i>=5:continue
        for size in [(90,500),(530,101),(1000,500)]:
            for edit in [[4,1,0],[1,.5,.5],[.5,0,1]]:
                for limit in [0,8,20]:
                    f=tile(im,*size,edit,limit)
                    checks=set(f.get_flattened_data())
                    for c in [(255,0,0),(0,255,0),(0,0,255),(255,255,0)]:
                        assert c in checks
    state=dict(year='2026',repeat=False,gap=0,stretch=8,bg='#111111',colors=default)
    for mode in range(len(modes)):
        state['mode']=mode
        plan=arrange(state,meta,42)
        for s in plan:s['edit']=[3,.1,.9]
        out=render(state,plan,meta,3840,True)
        for s in plan:
            rect=[round(v*(out.height/H if i%2 else out.width/W)) for i,v in enumerate(s['box'])]
            pixels=set(out.crop(rect).get_flattened_data())
            assert {(255,0,0),(0,255,0),(0,0,255),(255,255,0)}<=pixels,(mode,rect)
    print('Full frame: all 1200 exported photos retained four color markers')


