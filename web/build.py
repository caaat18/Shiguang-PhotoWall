"""Build a self-contained, offline HTML, with original fonts and their licenses."""
from pathlib import Path
import base64
import json

root=Path(__file__).resolve().parent
dest=root.parent.parent/'拾光照片墙-离线网页版-v2.1.2'/'拾光照片墙.html'
dest.parent.mkdir(exist_ok=True)
cities=json.loads((root.parent/'cities.json').read_text(encoding='utf8'))
js='const cities='+json.dumps(cities,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')+';\n'
js+='\n'.join((root/file).read_text(encoding='utf8') for file in [
    'engine.js','media.js','paint.js','titles.js','ui.js','files.js','save.js','quicktime.js','export.js'])
fonts=root.parent/'fonts'
css=[]
for key in ('brush','happy','pen'):
    license_text=(fonts/(key+'-OFL.txt')).read_text(encoding='utf8')
    data=base64.b64encode((fonts/(key+'.ttf')).read_bytes()).decode('ascii')
    css.append('/* '+license_text+' */\n'+
        '@font-face{font-family:SG'+key+';src:url(data:font/ttf;base64,'+data+') format("truetype");font-display:swap}')
html=(root/'index.html').read_text(encoding='utf8').replace('/*FONTS*/','\n'.join(css)).replace('/*APP*/',js)
dest.write_text(html,encoding='utf8')
print(dest,dest.stat().st_size)
