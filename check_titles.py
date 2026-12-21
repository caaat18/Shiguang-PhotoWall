"""Windows regression tests for portrait margins, text layers, old projects and exports."""
from tempfile import TemporaryDirectory
from time import monotonic
import wave
from main import *
from motion import frame_source,video_size,encode,av
from unittest.mock import patch

def verify(folder, app):
    def wait_for_job():
        start=monotonic()
        while win.job:
            app.processEvents()
            if monotonic()-start>60:raise TimeoutError()
    win=Window(folder)
    win.show();app.processEvents()
    win.tabs.setCurrentIndex(1)
    meta={}
    for i in range(35):
        p=folder/f'{i}.png'
        Image.new('RGB',(240 if i%2 else 120,160),(100,i*3,175)).save(p)
        meta[str(p)]=info(str(p))
    s=win.state
    win.meta=meta
    s.update(canvas=5,paths=list(meta),lines=2,layout=0)
    win.generate();win.refresh()
    for lines in [1,2]:
        for left,top in [(8,12),(28,32),(0,0),(47,47)]:
            cfg=dict(s,verticalMargin=left,topMargin=top,lines=lines)
            outer,inner=shape(cfg)
            assert abs(min(r[0] for r in inner)/W-left/100)<.000001
            assert abs(min(r[1] for r in inner)/H-top/100)<.000001
            assert abs(sum((r-l)*(b-t) for l,t,r,b in outer+inner)-W*H)<.01
            pl=arrange(cfg,meta,17)
            assert len(pl)==len(meta)
    print('Margins and coverage OK')
    old={k:v for k,v in s.items() if k not in ['opacity','signature','topMargin','verticalMargin','title','titleFont','titleFontPath'] and not k.startswith('sign')}
    path=folder/'old.sgwall'
    path.write_text(json.dumps(old),encoding='utf8')
    win.load(path);wait_for_job()
    assert win.state['opacity']==100 and win.state['signEnabled']==False
    win.titleEdit.setText('摄影总结');win.titleEdit.editingFinished.emit()
    s=win.state
    assert s['title']=='摄影总结' and s['layout']==6
    win.titleFace.activated.emit(7)
    win.signEdit.setText('猫吃鱼');win.signEdit.editingFinished.emit()
    win.signFace.activated.emit(9)
    win.numbers['signSize'].setValue(8)
    win.selectors['signFill'].activated.emit(1)
    win.selectors['lines'].activated.emit(1)
    win.numbers['opacity'].setValue(66)
    win.numbers['signOpacity'].setValue(80)
    assert s['titleFont']==7 and s['signFont']==9 and s['signature']=='猫吃鱼'
    assert s['opacity']==66 and s['signOpacity']==80
    win.write(folder/'new.sgwall')
    win.undo.click();assert win.state['signOpacity']==100
    win.redo.click();assert win.state['signOpacity']==80
    win.load(folder/'new.sgwall');wait_for_job()
    assert win.state==s
    s=win.state;plan=win.plan()
    print('Old/new projects, panel, undo, redo OK')
    # Early 2.1 projects could store arbitrary text with font zero.
    legacy=folder/'legacy210.sgwall'
    legacy.write_text(json.dumps(dict(s,titleFont=0)),encoding='utf8')
    win.load(legacy);wait_for_job()
    assert win.state['title']=='摄影总结' and win.state['titleFont']==1
    win.titleFace.activated.emit(0)
    win.setting('year','2027',True)
    win.titleFace.activated.emit(8)
    assert win.state['titleFont']==8
    win.titleFace.activated.emit(0)
    template=copy.deepcopy(win.state)
    assert template==dict(s,titleFont=0,title='',year='2027')
    reference=render(template,win.plan(),meta,540,True)
    for custom in ('2026','摄影总结'):
        win.titleEdit.setText(custom);win.titleEdit.editingFinished.emit()
        assert win.state==dict(template,title=custom,titleFont=1)
        assert win.titleFace.itemText(0)=='模板数字' and not win.titleFace.view().isRowHidden(0)
        assert ImageChops.difference(reference,render(win.state,win.plan(),meta,540,True)).getbbox()
        win.titleFace.activated.emit(0)
        assert win.state==template and win.titleEdit.text()=='' and win.year.value()==2027
        assert ImageChops.difference(reference,render(win.state,win.plan(),meta,540,True)).getbbox() is None
        win.undo.click();assert win.state['title']==custom
        win.redo.click();assert win.state==template
    win.write(folder/'template.sgwall')
    win.load(folder/'template.sgwall');wait_for_job()
    assert win.state==template and win.titleFace.currentIndex()==0
    win.load(folder/'new.sgwall');wait_for_job()
    s=win.state;plan=win.plan()
    print('2.1.0 migration, manual digits, template restore + preserved layout and signature OK')
    # Manual activation is distinct from automatic or restored layout changes.
    assert win.state['layout']==6 and win.state['title']=='摄影总结' and win.state['titleFont']==7
    win.selectors['layout'].activated.emit(7)
    win.state['titleFontPath']='old.ttf'
    win.plan()[0]['lock']=True
    previous=copy.deepcopy(win.state)
    win.selectors['layout'].activated.emit(6)
    expected=dict(previous,layout=6,title='',titleFont=0,titleFontPath='')
    assert win.state==expected and win.titleFace.currentIndex()==0 and not win.titleEdit.text()
    win.undo.click();assert win.state==previous
    win.redo.click();assert win.state==expected
    win.undo.click()
    win.titleEdit.setText('又一年');win.titleEdit.editingFinished.emit()
    assert win.state==dict(previous,layout=6,title='又一年',titleFont=1)
    win.undo.click();assert win.state==previous
    win.titleFace.activated.emit(8)
    assert win.state==dict(previous,layout=6,title='',titleFont=8)
    win.selectors['layout'].activated.emit(6)
    assert win.state==expected
    win.plan()[0]['lock']=False
    win.selectors['layout'].activated.emit(0)
    win.state.update(title='摄影总结',titleFont=7)
    win.selectors['layout'].activated.emit(6)
    assert not win.state['title'] and win.state['titleFont']==0
    assert win.state['signature']=='猫吃鱼' and win.state['layout']==6
    win.load(folder/'new.sgwall');wait_for_job()
    assert win.state['title']=='摄影总结' and win.state['titleFont']==7
    s=win.state;plan=win.plan()
    print('2.1.2 manual layout switch, automatic title/font entry, undo, redo and reload OK')
    raw=render(dict(s,opacity=0,signOpacity=0),plan,meta,420)
    assert ImageChops.difference(raw,render(dict(s,layout=7),plan,meta,420)).getbbox() is None
    assert ImageChops.difference(raw,render(dict(s,signOpacity=0),plan,meta,420)).getbbox()
    assert ImageChops.difference(raw,render(dict(s,opacity=0),plan,meta,420)).getbbox()
    for k in range(10):
        cfg=dict(s,titleFont=k)
        if k==6:cfg['titleFontPath']=str(Path('fonts/brush.ttf').absolute())
        assert ImageChops.difference(raw,render(dict(cfg,signEnabled=False),plan,meta,420,True)).getbbox()
    for k in range(12):
        for lines in (0,1,2):
            cfg=dict(s,style=k,stroke=3,lines=lines,signFill=k%3)
            assert ImageChops.difference(raw,render(cfg,plan,meta,420)).getbbox()
    print('Fonts, opacity, 36 text effects OK')
    for k in range(14):
        cfg=dict(s,animation=k,footer=True)
        w,h=video_size(cfg,True)
        frame=frame_source(cfg,plan,meta,w,h,[.1,.37],False)
        assert frame(.4).size==(w,h)
        if k!=7:assert frame(1).tobytes()==frame(.99).tobytes()
    print('14 animations OK')
    for ext in ['png','jpg']:
        for batch in (True,False):
            def apply(dialog):
                sizes,formats=dialog.findChildren(QComboBox)
                sizes.setCurrentIndex(1)
                formats.setCurrentIndex(int(ext=='jpg'))
                dialog.findChild(QCheckBox).setChecked(batch)
                return QDialog.Accepted
            target=folder/f'测试图.{ext}'
            with patch.object(QDialog,'exec',apply),patch.object(QFileDialog,'getExistingDirectory',lambda *a:str(folder)),patch.object(QFileDialog,'getSaveFileName',lambda *a:(str(target),'')):
                win.output();wait_for_job()
            assert win.lastFolder==folder and win.exportFolder.isVisible()
            paths=list(folder.glob('*_方案*.'+ext)) if batch else [target]
            assert len(paths)==(3 if batch else 1)
            for p in paths:
                with Image.open(p) as im:
                    assert im.size==(2160,3840)
                    im.verify()
    print('8 single + batch PNG/JPG export checks passed')
    with wave.open(str(folder/'tone.wav'),'wb') as audio:
        audio.setparams((1,2,48000,0,'NONE','NONE'))
        audio.writeframes(bytes(96000))
    target=folder/'测试影片.mp4'
    s.update(seconds=3,animation=6,quality=0,music=str(folder/'tone.wav'))
    with patch.object(QFileDialog,'getSaveFileName',lambda *a:(str(target),'')):
        win.movie();wait_for_job()
    assert win.lastFolder==folder and str(target) in win.status.text()
    with av.open(str(target)) as video:
        assert video.streams.audio and len(list(video.decode(video=0)))==72
    try:
        with pending_export(target) as tmp:
            tmp.write_bytes(b'simulated failure')
            raise OSError()
    except OSError:pass
    assert target.stat().st_size>256 and not list(folder.glob('*.part'))
    print('MP4, AAC, location and interrupted-write checks passed')
    win.close()

if __name__=='__main__':
    app=QApplication([]);app.setStyle('Fusion')
    with TemporaryDirectory() as root:verify(Path(root),app)

