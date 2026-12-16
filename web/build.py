from pathlib import Path
import json
root=Path(__file__).resolve().parent
dest=root.parent.parent/'拾光照片墙-离线网页版'/'拾光照片墙.html'
dest.parent.mkdir(exist_ok=True)
cities=json.loads((root.parent/'cities.json').read_text(encoding='utf8'))
js='const cities='+json.dumps(cities,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')+';\n'
js+='\n'.join((root/file).read_text(encoding='utf8') for file in ['engine.js','media.js','paint.js','ui.js','files.js','export.js'])
dest.write_text((root/'index.html').read_text(encoding='utf8').replace('/*APP*/',js),encoding='utf8')
print(dest,dest.stat().st_size)
