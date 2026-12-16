import sys,json,copy,traceback
from pathlib import Path
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from PIL.ImageQt import ImageQt
from wall import *

def pix(im):
    return QPixmap.fromImage(ImageQt(im))
def button(text,fn,kind=''):
    b=QPushButton(text);b.setObjectName(kind)
    b.clicked.connect(lambda:fn())
    b.setCursor(Qt.PointingHandCursor)
    return b
def layout(parent,h=False,margin=0,space=9):
    l=QHBoxLayout(parent) if h else QVBoxLayout(parent)
    l.setContentsMargins(*([margin]*4));l.setSpacing(space)
    return l
def row(l,*items):
    r=layout(None,True)
    for item in items:
        if item==None:r.addStretch()
        else:r.addWidget(QLabel(item) if isinstance(item,str) else item)
    l.addLayout(r)
def combo(items):
    c=QComboBox();c.addItems(items);return c
def spin(a,b,v,suffix=''):
    c=QSpinBox();c.setRange(a,b);c.setValue(v);c.setSuffix(suffix);return c
def label(s,kind='sub'):
    a=QLabel(s);a.setObjectName(kind);return a
def paint(b,colors):
    fill=colors[0] if len(colors)==1 else 'qlineargradient(x1:0,y1:0,x2:1,y2:0,'+','.join('stop:'+str(i/2)+' '+c for i,c in enumerate(colors))+')'
    b.setStyleSheet('background:'+fill+';border:1px solid rgba(128,128,128,0.3);min-width:24px;')
def fresh():
    return dict(copy.deepcopy(options),canvas=7,year='2026',mode=0,gap=0,stretch=20,extend=True,colors=default[:],bg='#ffffff',repeat=False,paths=[],plans=[[],[],[]],index=0)

class Job(QThread):
    done=Signal(object,str)
    def run(self):
        try:self.done.emit(self.fn(),'')
        except Exception as e:self.done.emit(None,str(e))

class View(QGraphicsView):
    def __init__(self,w):
        super().__init__();self.w=w;self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setMouseTracking(True);self.zoom=1;self.start=None;self.drag=None
    def fit(self):
        if self.sceneRect().width()>0:
            self.resetTransform()
            scale=min((self.viewport().width()-36)/self.sceneRect().width(),(self.viewport().height()-36)/self.sceneRect().height())*self.zoom
            self.scale(max(.01,scale),max(.01,scale))
            self.w.percent.setText(f'{self.zoom:.0%}')
    def resizeEvent(self,e):
        super().resizeEvent(e);self.fit()
    def change(self,k):
        self.zoom=min(10,max(1,self.zoom*k)) if k else 1;self.fit()
    def wheelEvent(self,e):self.change(1.2 if e.angleDelta().y()>0 else 1/1.2)
    def hit(self,e):
        pos=self.mapToScene(e.position().toPoint())
        for i,s in enumerate(self.w.plan()):
            if self.rectFor(s).contains(pos):return i
    def rectFor(self,s):
        x,y,r,b=s['box'];a=self.sceneRect().width()/W;d=board.body_height(self.w.state,self.sceneRect().width())/H
        return QRectF(x*a,y*d,(r-x)*a,(b-y)*d)
    def mousePressEvent(self,e):
        i=self.hit(e);self.start=None
        if e.button()==Qt.RightButton:
            if i!=None:self.w.menu(i,e.globalPosition().toPoint())
            return
        if e.button()==Qt.MiddleButton or e.modifiers() & Qt.ControlModifier or i==None:
            self.drag=e.position();self.setCursor(Qt.ClosedHandCursor)
        elif not self.w.plan()[i]['lock']:
            self.start=i;self.setCursor(Qt.ClosedHandCursor)
    def mouseMoveEvent(self,e):
        if self.drag!=None:
            d=e.position()-self.drag;self.drag=e.position()
            for bar,v in [(self.horizontalScrollBar(),d.x()),(self.verticalScrollBar(),d.y())]:bar.setValue(bar.value()-round(v))
        else:
            i=self.hit(e)
            self.setCursor(Qt.PointingHandCursor if i!=None else Qt.ArrowCursor)
            self.w.highlight.setVisible(i!=None)
            if i!=None:self.w.highlight.setRect(self.rectFor(self.w.plan()[i]))
    def leaveEvent(self,e):
        if hasattr(self.w,'highlight'):self.w.highlight.hide()
    def mouseReleaseEvent(self,e):
        i=self.hit(e);j=self.start;self.start=self.drag=None;self.unsetCursor()
        if i!=None and j!=None and i!=j and not self.w.plan()[i]['lock']:self.w.swap(i,j)
    def mouseDoubleClickEvent(self,e):
        self.start=None
        i=self.hit(e)
        if i!=None:self.w.edit(i)
        elif not self.w.state['paths']:self.w.add()

class Window(QMainWindow):
    progress=Signal(int)
    def __init__(self,root=None):
        super().__init__()
        self.root=Path(root or QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
        self.root.mkdir(exist_ok=True,parents=True)
        self.auto=self.root/'autosave.json'
        self.dark=not (self.root/'light').exists()
        self.setWindowTitle('拾光照片墙');self.resize(1360,860);self.setMinimumSize(1000,620)
        self.setAcceptDrops(True)
        self.state=fresh();self.history=[];self.future=[];self.meta={};self.job=None
        main=QWidget();self.setCentralWidget(main);outer=layout(main,space=1)
        top=QFrame();top.setObjectName('panel');outer.addWidget(top)
        strip=layout(top,True,14)
        self.theme=button('',self.switch)
        self.undo=button('撤销',lambda:self.back(False));self.redo=button('重做',lambda:self.back(True))
        self.export=button('导出图片  ↗',self.output,'primary')
        row(strip,label('拾光照片墙','brand'),None,button('新建',self.clear),button('打开工程',self.open),button('保存工程',self.save),self.undo,self.redo,self.theme,self.export)
        content=layout(None,True,space=1);outer.addLayout(content,1)
        center=layout(None,margin=14,space=10);content.addLayout(center,1)
        self.count=label('','title');self.percent=button('100%',lambda:self.view.change(0))
        row(center,self.count,button('＋  导入照片',self.add,'primary'),button('导入文件夹',self.folder),None,button('－',lambda:self.view.change(1/1.25)),self.percent,button('＋',lambda:self.view.change(1.25)))
        self.view=View(self);center.addWidget(self.view,1)
        self.status=label('');self.progress.connect(lambda n:self.status.setText(f'正在制作视频  {n}%'));self.status.setMinimumWidth(285);self.status.setWordWrap(True)
        row(center,self.status,None,label('滚轮缩放   ·   Ctrl 拖动画布'))
        self.cards=[]
        cards=layout(None,True,space=12);center.addLayout(cards)
        for j in range(3):
            b=button('    方案 '+str(j+1),lambda j=j:self.select(j),'card');b.setCheckable(True);b.setIconSize(QSize(154,84));b.setMinimumHeight(103)
            cards.addWidget(b,1);self.cards.append(b)
        side=QFrame();side.setObjectName('panel');side.setFixedWidth(292)
        scroll=QScrollArea();scroll.setWidget(side);scroll.setWidgetResizable(True);scroll.setFixedWidth(310)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content.addWidget(scroll)
        controls=layout(side,margin=12,space=9)
        self.year=spin(1000,9999,2026);self.year.setKeyboardTracking(False)
        row(controls,label('年份','title'),None,self.year)
        self.ratio=combo(board.choices)
        row(controls,'画布比例',None,self.ratio)
        self.ratio.activated.connect(self.canvasChoice)
        self.sides=spin(2,12,8,' %');self.sides.setKeyboardTracking(False)
        self.sides.valueChanged.connect(lambda v:self.setting('sides',v,True))
        self.year.editingFinished.connect(lambda:self.setting('year',str(self.year.value()),True))
        self.tabs=QTabWidget();self.tabs.setMinimumHeight(245);self.tabs.setDocumentMode(False);controls.addWidget(self.tabs,1)
        def page(title):
            panel=QWidget()
            sc=QScrollArea();sc.setWidgetResizable(True);sc.setWidget(panel)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.tabs.addTab(sc,title)
            v=layout(panel,margin=7,space=8)
            return v
        outerControls=controls
        controls=page('排版')
        self.stats=label('');controls.addWidget(self.stats)
        self.selectors={}
        def selector(k,items,title=''):
            c=combo(items);self.selectors[k]=c
            if title:row(controls,label(title),c)
            else:controls.addWidget(c)
            c.activated.connect(lambda i:self.setting(k,i,k in ('layout','pattern','lines')))
            return c
        selector('layout',layouts,'布局')
        selector('pattern',['智能排版','整齐网格','主图突出'],'排版')
        row(controls,'两侧间距',None,self.sides)
        self.coverBtn=button('选择背景主照片',self.pickCover);controls.addWidget(self.coverBtn)
        self.mode=combo(modes);row(controls,label('排序'),self.mode)
        self.mode.activated.connect(lambda j:self.setting('mode',j,True))
        self.regions=button('分配照片区域',self.assign);controls.addWidget(self.regions)
        self.repeat=QCheckBox('允许重复');self.extend=QCheckBox('智能补边')
        self.extend.clicked.connect(lambda v:self.setting('extend',v))
        self.repeat.clicked.connect(lambda v:self.setting('repeat',v,True))
        row(controls,self.repeat,self.extend)
        self.stretch=spin(0,20,20,' %');self.gap=spin(0,80,0,' px')
        for title,k,c in [('拉伸上限','stretch',self.stretch),('照片间距','gap',self.gap)]:
            row(controls,title,None,c)
            c.setKeyboardTracking(False);c.valueChanged.connect(lambda v,k=k:self.setting(k,v))
        self.bg=button('',lambda:self.choose(-1));self.bg.setFixedWidth(82)
        row(controls,'背景颜色',None,self.bg)
        controls.addStretch()
        controls=page('文字')
        selector('lines',['单行  2026','双行  20 / 26','竖排'],'格式')
        self.numbers={}
        for key,title,lo,hi,unit in [('size','大小',15,150,' %'),('dx','水平位置',-100,100,' %'),('dy','垂直位置',-100,100,' %'),('stroke','描边',0,12,' ‰')]:
            c=spin(lo,hi,options[key],unit)
            c.setKeyboardTracking(False);self.numbers[key]=c
            c.valueChanged.connect(lambda v,k=key:self.setting(k,v,k!='stroke'))
            row(controls,title,None,c)
        self.ink=button('',lambda:self.chooseColor('ink'));self.ink.setFixedWidth(86)
        row(controls,'描边颜色',None,self.ink)
        selector('style',styles,'数字材质')
        self.solid=button('选择纯色',lambda:self.chooseColor('solid'))
        controls.addWidget(self.solid)
        controls.addStretch()
        controls=page('样式')
        selector('direction',['从上到下','从左到右'],'渐变方向')
        row(controls,'渐变色',None,button('原色',lambda:self.setting('colors',default[:])))
        self.swatches=[button('',lambda i=i:self.choose(i)) for i in range(3)]
        row(controls,*self.swatches)
        controls.addWidget(label('照片取色推荐'))
        self.suggestions=[]
        for i in range(3):
            b=button('',lambda i=i:self.setting('colors',self.pal[i][:]));b.setFixedHeight(22)
            controls.addWidget(b);self.suggestions.append(b)
        selector('tone',tones,'统一色调')
        self.power=spin(0,100,55,' %');self.power.setKeyboardTracking(False)
        self.power.valueChanged.connect(lambda v:self.setting('strength',v))
        row(controls,'调色强度',None,self.power);controls.addStretch()
        controls=page('年度')
        self.details=QLabel();self.details.setWordWrap(True);self.details.setTextFormat(Qt.PlainText);self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        controls.addWidget(self.details)
        self.footer=QCheckBox('底部显示年度数据');self.footer.clicked.connect(lambda v:self.setting('footer',v))
        controls.addWidget(self.footer)
        self.caption=QLineEdit();self.caption.setMaxLength(48);self.caption.setPlaceholderText('自定义年度标题')
        self.caption.editingFinished.connect(lambda:self.setting('caption',self.caption.text()))
        controls.addWidget(self.caption)
        controls.addWidget(label('年度代表色'))
        self.yearcolor=QLabel();self.yearcolor.setFixedHeight(24);controls.addWidget(self.yearcolor)
        controls.addStretch()
        controls=page('动画')
        selector('animation',animations,'动画效果')
        self.shuffleReveal=QCheckBox('随机出场')
        self.shuffleReveal.clicked.connect(lambda v:self.setting('shuffleReveal',v))
        controls.addWidget(self.shuffleReveal)
        selector('quality',['720p','1080p','4K'],'视频清晰度')
        self.portrait=QCheckBox('竖屏  9 ∶ 16');self.portrait.clicked.connect(lambda v:self.setting('portrait',v))
        self.follow=QCheckBox('跟随画布比例');self.follow.clicked.connect(lambda v:self.setting('follow',v))
        controls.addWidget(self.follow);controls.addWidget(self.portrait)
        self.duration=spin(3,60,8,' 秒');self.duration.setKeyboardTracking(False)
        self.duration.valueChanged.connect(lambda v:self.setting('seconds',v))
        row(controls,'时长',None,self.duration)
        self.audioLabel=label('');self.audioLabel.setWordWrap(True)
        controls.addWidget(self.audioLabel)
        row(controls,button('选择音乐',self.audioFile),button('清除',lambda:self.setting('music','')))
        self.previewBtn=button('预览动画',self.previewMovie);controls.addWidget(self.previewBtn)
        self.movieBtn=button('导出 MP4',self.movie,'primary');controls.addWidget(self.movieBtn);controls.addStretch()
        controls=outerControls

        self.reflow=button('重新生成三套方案',self.shuffle,'primary');controls.addWidget(self.reflow)
        self.manage=button('管理照片',self.library);controls.addWidget(self.manage)
        for seq,fn in [('Ctrl+Z',self.undo.click),('Ctrl+Y',self.redo.click),('Ctrl+S',self.save),('Ctrl+O',self.open),('Ctrl+I',self.add)]:
            QShortcut(QKeySequence(seq),self,activated=fn)
        self.styleUI();self.refresh(False)
        if self.auto.exists():QTimer.singleShot(0,lambda:self.load(self.auto))
    def switch(self):
        self.dark=not self.dark
        p=self.root/'light'
        if self.dark:p.unlink(missing_ok=True)
        else:p.touch()
        self.styleUI()
    def styleUI(self):
        self.theme.setText('浅色' if self.dark else '深色')
        bg,panel,btn,fg,muted,line,accent,hover=('#131519','#1e2127','#292d35','#f3f5f8','#a2acbb','#363b45','#a6ebd1','#38414b') if self.dark else ('#eef1f4','#ffffff','#f0f3f5','#18232b','#526373','#dae0e4','#81dfbf','#dbeae6')
        self.setStyleSheet(f"""
        QWidget{{font: 14px "Microsoft YaHei UI";color:{fg};background:{bg};}}
        QFrame#panel,QDialog,QMenu,QMessageBox{{background:{panel};}}
        QLabel,QCheckBox{{background:transparent;}}
        QLabel#sub{{color:{muted};font-size:12px;}}
        QLabel#brand{{font-size:21px;font-weight:700;}}
        QLabel#title{{font-size:16px;font-weight:600;}}
        QPushButton,QSpinBox,QComboBox{{background:{btn};border:1px solid transparent;border-radius:7px;padding:7px 10px;}}
        QPushButton:hover,QMenu::item:selected{{background:{hover};}}
        QPushButton#primary{{background:{accent};color:#12382c;font-weight:600;padding:9px 15px;}}
        QPushButton#primary:hover{{background:#79d6b3;}}
        QPushButton:disabled,QPushButton#primary:disabled{{color:{muted};background:{btn};}}
        QPushButton#card{{background:{panel};padding:2px;}}
        QPushButton#card:checked{{border:2px solid #46b692;}}
        QTabWidget::pane{{border:none;background:{panel};}}
        QTabBar::tab{{padding:8px 8px;color:{muted};background:{panel};}}
        QTabBar::tab:selected{{border-bottom:2px solid #46b692;color:{fg};}}
        QLineEdit{{padding:5px;background:{btn};}}
        QScrollArea,QGraphicsView{{border:0;}}
        QMenu::item{{padding:8px 24px;}}
        QComboBox QAbstractItemView,QListWidget{{background:{panel};selection-background-color:#347960;selection-color:white;}}
        QToolTip{{background:{panel};color:{fg};border:1px solid {line};}}
        """)
    def plan(self):return self.state['plans'][self.state['index']]
    def message(self,s):QMessageBox.information(self,'拾光照片墙',s)
    def ask(self,s):return QMessageBox.question(self,'拾光照片墙',s)==QMessageBox.Yes
    def remember(self):
        self.history.append(copy.deepcopy(self.state));self.history=self.history[-20:];self.future=[]
    def back(self,redo):
        a,b=(self.future,self.history) if redo else (self.history,self.future)
        if a:b.append(self.state);self.state=a.pop();self.refresh()
    def write(self,path):
        try:
            p=Path(path);tmp=p.with_suffix(p.suffix+'.tmp')
            tmp.write_text(json.dumps(self.state,ensure_ascii=False),encoding='utf8');tmp.replace(p)
        except Exception as e:self.message('保存失败 '+str(e))
    def refresh(self,save=True,redraw=True):
        s=self.state;n=len(s['paths'])
        if len(self.meta)>n+80:
            active={p for item in [s,*self.history,*self.future] for p in item['paths']}
            self.meta={p:v for p,v in self.meta.items() if p in active}
        self.count.setText(f'{n} 张照片')
        self.undo.setEnabled(bool(self.history));self.redo.setEnabled(bool(self.future))
        for c,k in [(self.year,'year'),(self.sides,'sides'),(self.gap,'gap'),(self.stretch,'stretch')]:
            c.blockSignals(True);c.setValue(int(s[k]));c.blockSignals(False)
        self.mode.setCurrentIndex(s['mode']);self.repeat.setChecked(s['repeat']);self.extend.setChecked(s['extend'])
        for k,c in self.selectors.items():c.setCurrentIndex(s[k])
        for c,k in [(self.power,'strength'),(self.duration,'seconds')]:
            c.blockSignals(True);c.setValue(s[k]);c.blockSignals(False)
        self.shuffleReveal.setVisible(s['animation']==1)
        self.shuffleReveal.setChecked(s['shuffleReveal'])
        self.ratio.setItemText(6,f"自定义  {s['cw']} ∶ {s['ch']}" if s['canvas']==6 else '自定义')
        self.ratio.setCurrentIndex(s['canvas'])
        self.follow.setChecked(s['follow']);self.portrait.setVisible(not s['follow'])
        for k,c in self.numbers.items():
            c.blockSignals(True);c.setValue(s[k]);c.blockSignals(False)
        self.ink.setEnabled(bool(s['stroke']) and s['layout'] in (0,6));paint(self.ink,[s['ink']])
        self.tabs.setTabEnabled(1,s['layout']!=7)
        self.coverBtn.setVisible(s['layout']==3)
        overlay=s['layout'] in (0,6)
        self.solid.setVisible(overlay and s['style']==11)
        self.solid.setStyleSheet('background:'+s['solid']+';color:'+('#111111' if QColor(s['solid']).lightness()>128 else '#ffffff'))
        self.selectors['pattern'].setEnabled(s['layout'] in (0,6,7))
        self.numbers['stroke'].setEnabled(overlay)
        self.sides.setEnabled(s['layout']!=7)
        self.selectors['lines'].setItemText(0,'单行  '+s['year'])
        self.selectors['lines'].setItemText(1,'双行  '+s['year'][:2]+' / '+s['year'][2:])
        self.ratio.setItemText(7,'智能适配' if not n or s['canvas']!=7 else f"智能适配  {s['adaptive']:.2f} ∶ 1")
        self.regions.setVisible(s['layout']==4 or s['mode']==14)
        self.regions.setEnabled(bool(n))
        self.mode.setToolTip('时间相关排版优先使用拍摄时间，缺失时使用文件修改时间')
        self.selectors['style'].setEnabled(overlay)
        self.footer.setChecked(s['footer']);self.portrait.setChecked(s['portrait']);self.caption.setText(s['caption'])
        self.audioLabel.setText(Path(s['music']).name if s['music'] else '无背景音乐')
        self.previewBtn.setEnabled(bool(self.plan()));self.movieBtn.setEnabled(bool(self.plan()))
        if not redraw:
            if save:self.write(self.auto)
            return
        data=[self.meta[p] for p in s['paths']]
        a=sum(d['r']>1 for d in data);b=sum(d['r']<1 for d in data)
        self.stats.setText(f'横图 {a}    竖图 {b}    方图 {n-a-b}')
        self.details.setMaximumWidth(242)
        self.details.setText('\n\n'.join(k+'   '+v for k,v in summary(data)))
        for btn,title in zip(self.swatches,['左侧','中间','右侧'] if s['direction'] else ['顶部','中部','底部']):btn.setToolTip(title)
        paint(self.bg,[s['bg']])
        for b,c in zip(self.swatches,s['colors']):paint(b,[c])
        self.pal=palettes({p:self.meta[p] for p in s['paths']})
        paint(self.yearcolor,self.pal[0])
        for i,b in enumerate(self.suggestions):
            b.setEnabled(bool(n));paint(b,self.pal[i] if n else ['#777a80'])
        self.manage.setEnabled(bool(n));self.reflow.setEnabled(bool(n));self.export.setEnabled(bool(self.plan()))
        for j,b in enumerate(self.cards):
            b.setChecked(j==s['index']);b.setEnabled(bool(self.plan()))
            b.setIcon(QIcon(pix(render(s,s['plans'][j],self.meta,board.preview_width(s,280)))) if self.plan() else QIcon())
        scene=self.view.scene();scene.clear()
        pm=pix(render(s,self.plan(),self.meta,board.preview_width(s,1920)))
        scene.addPixmap(pm);self.view.setSceneRect(QRectF(pm.rect()))
        for a in self.plan():
            if a['lock']:
                rect=self.view.rectFor(a)
                scene.addRect(rect,QPen(QColor('#ffcb63'),3))
                mark=scene.addSimpleText('◆');mark.setBrush(QColor('#ffcb63'));mark.setPos(rect.topLeft());mark.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        self.highlight=scene.addRect(QRectF(),QPen(QColor('#98ffe0'),4));self.highlight.hide()
        self.view.fit()
        if not self.plan():
            hint='拖入照片或文件夹'
        elif s['pattern']==2 and s['layout'] in (0,6,7):hint='右键设为主图   ·   拖动换位'
        else:hint='拖动换位   ·   双击调整   ·   右键更多'
        self.status.setText(hint)
        if save:self.write(self.auto)
    def canvasChoice(self,i):
        s=self.state
        self.ratio.setCurrentIndex(s['canvas'])
        if i!=6:return self.setting('canvas',i,True)
        d=QDialog(self);d.setWindowTitle('自定义比例');l=layout(d,margin=18)
        a=spin(1,10000,s['cw']);b=spin(1,10000,s['ch'])
        row(l,'宽',a,'∶','高',b)
        ok=button('应用',d.accept,'primary')
        def check():ok.setEnabled(.25<=a.value()/b.value()<=4)
        a.valueChanged.connect(check);b.valueChanged.connect(check)
        row(l,label('1 ∶ 4  至  4 ∶ 1'),None,button('取消',d.reject),ok)
        if d.exec() and self.unlockOK():
            self.remember();s.update(canvas=6,cw=a.value(),ch=b.value())
            self.generate();self.refresh()
    def chooseColor(self,key):
        col=QColorDialog.getColor(QColor(self.state[key]),self)
        if col.isValid():self.setting(key,col.name())
    def setting(self,k,v,regen=False):
        if k=='footer' and self.state['canvas']:regen=True
        if k in ('lines','dx','dy','size','sides','year'):
            n=len(self.state['paths'])
            if full_page(self.state,n) and full_page(dict(self.state,**{k:v}),n):regen=False
        if self.state[k]==v:return
        if regen and (k!='mode' or v==14) and not self.unlockOK():self.refresh(False);return
        self.remember();self.state[k]=v
        if regen:self.generate(k=='mode' and v!=14)
        self.refresh(redraw=k not in ('seconds','quality','portrait','follow','music','animation','shuffleReveal'))
    def choose(self,i):
        c=QColorDialog.getColor(QColor(self.state['bg'] if i<0 else self.state['colors'][i]),self)
        if c.isValid():
            if i<0:self.setting('bg',c.name())
            else:
                colors=self.state['colors'][:];colors[i]=c.name();self.setting('colors',colors)
    def select(self,j):
        self.state['index']=j;self.refresh()
    def generate(self,keep=False):
        s=self.state;meta={p:self.meta[p] for p in s['paths']}
        if s['canvas']==7:
            s['adaptive']=board.auto_aspect([v['r'] for v in meta.values()])
        old=self.plan() if keep else None
        s['plans']=[arrange(s,meta,random.randrange(2**32),old) for _ in range(3)]
    def shuffle(self):
        self.remember();self.generate(True);self.refresh()
    def unlockOK(self):
        return not any(a['lock'] for plan in self.state['plans'] for a in plan) or self.ask('布局将改变并解除锁定，继续吗？')
    def swap(self,i,j):
        self.remember();a,b=self.plan()[i],self.plan()[j]
        for k in ['p','edit']:a[k],b[k]=b[k],a[k]
        self.refresh()
    def menu(self,i,pos):
        s=self.plan()[i];menu=QMenu(self)
        if self.state['layout'] in (0,6,7):
            def feature():
                if not self.unlockOK():return
                self.remember();self.state.update(pattern=2,cover=s['p']);self.generate();self.refresh()
            menu.addAction('设为主图',feature)
        menu.addAction('调整画面',lambda:self.edit(i))
        def lock():
            self.remember();s['lock']=not s['lock'];self.refresh()
        menu.addAction('解锁' if s['lock'] else '锁定位置',lock)
        menu.addAction('替换照片',lambda:self.replace(i))
        menu.addAction('移除照片',lambda:self.remove([s['p']]))
        menu.exec(pos)
    def edit(self,i):
        s=self.plan()[i];x,y,r,b=s['box']
        dlg=QDialog(self);dlg.setWindowTitle('调整画面');l=layout(dlg,margin=20)
        preview=QLabel();preview.setFixedSize(540,340);preview.setAlignment(Qt.AlignCenter);l.addWidget(preview)
        try:im=read(s['p'],1500)
        except Exception as e:return self.message(str(e))
        b=y+(b-y)*W/H/board.body_ratio(self.state)
        pad=min(self.state['gap'],r-x-1,b-y-1)
        r-=pad;b-=pad
        scale=min(540/(r-x),340/(b-y));sl=[]
        def values():return [c.value()/100 for c in sl]
        def update():
            preview.setPixmap(pix(tile(im,max(1,round((r-x)*scale)),max(1,round((b-y)*scale)),values(),self.state['stretch'],self.state['bg'],self.state['extend'])))
        for title,v,lo,hi in zip(['缩放','水平','垂直'],s['edit'],[50,0,0],[100,100,100]):
            c=QSlider(Qt.Horizontal);c.setRange(lo,hi);c.setValue(round(v*100));sl.append(c);row(l,title,c);c.valueChanged.connect(update)
        row(l,button('重置',lambda:[a.setValue(v) for a,v in zip(sl,[100,50,50])]),None,button('取消',dlg.reject),button('完成',dlg.accept,'primary'))
        update()
        if dlg.exec():
            self.remember();s['edit']=values();self.refresh()
    def runjob(self,title,fn,callback):
        if self.job:return
        self.status.setText(title);self.centralWidget().setDisabled(True);self.setAcceptDrops(False)
        job=self.job=Job(self);job.fn=fn
        def end(result,error):
            job.wait();self.job=None;job.deleteLater()
            self.centralWidget().setEnabled(True);self.setAcceptDrops(True)
            if error:self.status.setText('操作失败');self.message(error)
            else:callback(result)
        job.done.connect(end,Qt.QueuedConnection);job.start()
    def closeEvent(self,e):
        if self.job:e.ignore()
        else:e.accept()
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls():e.acceptProposedAction()
    def dropEvent(self,e):
        self.importPaths([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])
    def files(self,multi=True):
        dialog=QFileDialog.getOpenFileNames if multi else QFileDialog.getOpenFileName
        return dialog(self,'选择照片','','照片 (*.jpg *.jpeg *.png *.webp)')[0]
    def add(self):
        files=self.files()
        if files:self.importPaths(files)
    def folder(self):
        p=QFileDialog.getExistingDirectory(self,'导入文件夹')
        if p:self.importPaths([p])
    def importPaths(self,files):
        if not self.unlockOK():return
        existing={os.path.normcase(p) for p in self.state['paths']}
        def work():
            data={};bad=[]
            for src in files:
                src=Path(src)
                for path in sorted(src.rglob('*')) if src.is_dir() else [src]:
                    p=str(path.absolute())
                    if path.suffix.lower() not in ('.jpg','.jpeg','.png','.webp') or os.path.normcase(p) in existing:continue
                    existing.add(os.path.normcase(p))
                    try:data[p]=info(p)
                    except Exception:bad.append(path.name)
            return data,bad
        def done(result):
            data,bad=result
            if data:
                self.remember();self.meta.update(data);self.state['paths'].extend(data);self.generate();self.refresh()
            else:self.status.setText('没有可新增的照片')
            if bad:self.message(f'跳过 {len(bad)} 张无法读取的照片\n'+'\n'.join(bad[:6]))
        self.runjob('正在读取照片…',work,done)
    def replace(self,i):
        p=self.files(False)
        if not p:return
        p=os.path.abspath(p)
        if p in self.state['paths']:return self.message('照片已在工程中，可拖动换位')
        try:self.meta[p]=info(p)
        except Exception as e:return self.message(str(e))
        self.remember();old=self.plan()[i]['p']
        if self.state['cover']==old:self.state['cover']=p
        if old in self.state['regions']:self.state['regions'][p]=self.state['regions'].pop(old)
        self.state['paths'][self.state['paths'].index(old)]=p
        for plan in self.state['plans']:
            for a in plan:
                if a['p']==old:a.update(p=p,edit=[1,.5,.5])
        self.refresh()
    def remove(self,paths):
        if paths and self.unlockOK():
            self.remember();self.state['paths']=[p for p in self.state['paths'] if p not in paths]
            self.generate();self.refresh()
    def library(self):
        d=QDialog(self);d.resize(760,520);d.setWindowTitle('管理照片');l=layout(d,margin=15)
        grid=QListWidget();grid.setViewMode(QListView.IconMode);grid.setResizeMode(QListView.Adjust);grid.setIconSize(QSize(112,88));grid.setGridSize(QSize(140,122))
        grid.setSelectionMode(QAbstractItemView.ExtendedSelection);l.addWidget(grid)
        for p in self.state['paths']:
            item=QListWidgetItem(QIcon(pix(thumb(p,self.meta[p]['m']))),Path(p).name);item.setToolTip(p);grid.addItem(item)
        row(l,button('全选',grid.selectAll),None,button('关闭',d.reject),button('移除选中',d.accept))
        if d.exec():self.remove([a.toolTip() for a in grid.selectedItems()])
    def clear(self):
        if not self.state['paths'] or self.ask('新建会替换自动保存的进度，继续吗？'):
            self.remember();thumb.cache_clear();self.state=fresh();self.refresh()
    def save(self):
        p=QFileDialog.getSaveFileName(self,'保存工程',self.state['year']+' 年度照片墙.sgwall','拾光工程 (*.sgwall)')[0]
        if p:self.write(p)
    def open(self):
        p=QFileDialog.getOpenFileName(self,'打开工程','','拾光工程 (*.sgwall)')[0]
        if p:self.load(Path(p))
    def load(self,file):
        try:
            s=json.loads(file.read_text(encoding='utf8'))
            if isinstance(s,dict) and 'extend' not in s:
                s['extend']=True
                if file==self.auto and s.get('stretch') in (8,15):s['stretch']=20
            if isinstance(s,dict):
                if s.setdefault('sides',4) not in range(2,13):raise ValueError('无效间距')
                if 'canvas' not in s:s['follow']=False
                for k,v in options.items():s.setdefault(k,copy.deepcopy(v))
            if not isinstance(s,dict) or set(s)!=set(fresh()) or len(s['plans'])!=3 or not (len(s['year'])==4 and s['year'].isdigit()):raise ValueError('无效工程')
            if not .25<=board.aspect(s)<=4 or s['lines'] not in range(3) or not 15<=s['size']<=150 or max(abs(s['dx']),abs(s['dy']))>100:raise ValueError('无效画布')
            if s["cover"] and not Path(s["cover"]).is_file():s["cover"]=""
            missing=[p for p in s['paths'] if not Path(p).is_file()]
            if missing:
                root=QFileDialog.getExistingDirectory(self,f'{len(missing)} 张原图缺失，选择原图目录')
                if not root:return
                lookup={}
                for q in Path(root).rglob('*'):
                    if q.is_file():lookup.setdefault(q.name,[]).append(str(q))
                change={}
                for p in missing:
                    candidates=lookup.get(Path(p).name,[])
                    if len(candidates)!=1:raise ValueError('未找到唯一匹配的原图 '+p)
                    change[p]=candidates[0]
                s['regions']={change.get(p,p):v for p,v in s['regions'].items()}
                s['paths']=[change.get(p,p) for p in s['paths']]
                for plan in s['plans']:
                    for a in plan:a['p']=change.get(a['p'],a['p'])
        except Exception as e:return self.message('读取工程失败 '+str(e))
        def work():
            data={p:info(p) for p in s['paths']}
            if data and not any(s['plans']):s['plans']=[arrange(s,data,j) for j in range(3)]
            for plan in s['plans']:
                for a in plan:
                    if a['edit'][0]>1:a['edit']=[1,.5,.5]
                render(s,plan,data,420)
            return data
        def done(data):
            if file!=self.auto:self.remember()
            self.meta.update(data);self.state=s;self.refresh()
        self.runjob('正在恢复工程…',work,done)
    def pickCover(self):
        p=self.files(False)
        if p:
            try:read(p,160)
            except Exception as e:return self.message(str(e))
            self.setting('cover',p)
    def assign(self):
        dlg=QDialog(self);dlg.setWindowTitle('分配照片区域');dlg.resize(760,530)
        l=layout(dlg,margin=18)
        grid=QListWidget();grid.setViewMode(QListView.IconMode);grid.setResizeMode(QListView.Adjust)
        grid.setIconSize(QSize(112,80));grid.setGridSize(QSize(134,118));grid.setSelectionMode(QListView.ExtendedSelection)
        l.addWidget(grid);s=self.state;tags=dict(s['regions'])
        labels=['自动','上方','数字之间','下方','数字内部']
        allowed=[0,2,4] if s['layout']==4 and s['mode']!=14 else [0,1,2,3]+([4] if s['layout']>=4 else [])
        labels+=['第 1 位','第 2 位','第 3 位','第 4 位']
        if s['layout'] in (1,2,3):allowed=[0,5,6,7,8]
        if allowed==[0,2,4]:labels[2]='数字外部'
        if full_page(s,len(s['paths'])):allowed=[0,1,2,3];labels[2]='中间'
        for p in s['paths']:
            v=tags.get(p,0)
            item=QListWidgetItem(QIcon(pix(thumb(p,self.meta[p]['m']))),labels[v]);item.setToolTip(p);grid.addItem(item)
        def settag(v):
            for item in grid.selectedItems():tags[item.toolTip()]=v;item.setText(labels[v])
            grid.clearSelection()
        row(l,*[button(labels[i],lambda i=i:settag(i)) for i in allowed],None,button('应用',dlg.accept,'primary'))
        if dlg.exec():self.setting('regions',tags,True)
    def audioFile(self):
        p=QFileDialog.getOpenFileName(self,'背景音乐','','音频 (*.wav *.mp3 *.aac *.m4a *.flac *.ogg)')[0]
        if p:self.setting('music',p)
    def previewMovie(self):
        from motion import frame_source,soundtrack,video_size
        s=self.state
        if s['animation']==6 and not s['music']:return self.message('请先选择音乐')
        try:
            beats=soundtrack(s['music'],s['seconds'])[1] if s['music'] else []
            frame=frame_source(s,self.plan(),self.meta,*video_size(s,True),beats,False)
        except Exception as e:return self.message(str(e))
        dlg=QDialog(self);dlg.setWindowTitle(animations[s['animation']]);l=layout(dlg)
        picture=QLabel();l.addWidget(picture);clock=QElapsedTimer();clock.start()
        timer=QTimer(dlg)
        def tick():
            u=clock.elapsed()/1000/s['seconds']
            picture.setPixmap(pix(frame(min(1,u))))
            if u>=1:timer.stop()
        tick();timer.timeout.connect(tick);timer.start(42);dlg.exec();timer.stop();timer.timeout.disconnect();dlg.deleteLater()
    def movie(self):
        from motion import encode
        s=self.state
        if s['animation']==6 and not s['music']:return self.message('请先选择音乐')
        p=QFileDialog.getSaveFileName(self,'导出视频',s['year']+' 年度照片墙.mp4','视频 (*.mp4)')[0]
        if not p:return
        self.runjob('正在制作视频…',lambda:encode(s,self.plan(),self.meta,p,self.progress.emit),lambda p:self.status.setText('已导出 '+Path(p).name))
    def output(self):
        dlg=QDialog(self);dlg.setWindowTitle('导出图片');l=layout(dlg,margin=20,space=14)
        size=combo(['原始尺寸','4K','8K','自定义']);width=spin(160,board.preview_width(self.state,12000),board.preview_width(self.state,W),' px');height=label('');fmt=combo(['PNG','JPG']);quality=spin(1,100,95,' %')
        batch=QCheckBox('批量导出三套方案')
        def update():
            width.setEnabled(size.currentIndex()==3)
            if size.currentIndex()!=3:width.setValue(board.preview_width(self.state,[W,3840,7680][size.currentIndex()]))
            h=board.body_height(self.state,width.value())+(round(width.value()*.068) if self.state['footer'] else 0)
            height.setText(' × '+str(h)+' px');quality.setEnabled(fmt.currentIndex()==1)
        row(l,'尺寸',size,width,height);row(l,'格式',fmt,None,'质量',quality);l.addWidget(batch)
        size.currentIndexChanged.connect(update);fmt.currentIndexChanged.connect(update);width.valueChanged.connect(update)
        row(l,None,button('取消',dlg.reject),button('导出',dlg.accept,'primary'));update()
        if not dlg.exec():return
        ext=fmt.currentText().lower();w=width.value();q=quality.value()
        if batch.isChecked():
            folder=QFileDialog.getExistingDirectory(self,'批量导出')
            if not folder:return
            stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            jobs=[(plan,str(Path(folder)/f"{self.state['year']}_{stamp}_方案{i+1}.{ext}")) for i,plan in enumerate(self.state['plans'])]
        else:
            path=QFileDialog.getSaveFileName(self,'导出图片',self.state['year']+' 年度总结.'+ext,ext.upper()+' (*.'+ext+')')[0]
            if not path:return
            if os.path.normcase(os.path.abspath(path)) in {os.path.normcase(p) for p in self.state['paths']+[self.state['cover']]}:return self.message('请另选文件名，避免覆盖原图')
            jobs=[(self.plan(),path)]
        def work():
            for plan,path in jobs:
                im=render(self.state,plan,self.meta,w,True)
                tmp=Path(path+'.part')
                im.save(tmp,'PNG' if ext=='png' else 'JPEG',quality=q,subsampling=0,compress_level=4)
                tmp.replace(path)
                del im
            return len(jobs)
        self.runjob('正在从原图导出…',work,lambda count:self.status.setText(f'已导出 {count} 张图片'))

if __name__=='__main__':
    app=QApplication(sys.argv);app.setApplicationName('ShiguangWall');app.setStyle('Fusion')
    app.setWindowIcon(QIcon(str(Path(__file__).with_name('icon.ico'))))
    if '--check' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            w=Window(root);w.show();app.processEvents()
            for i in range(20):
                p=str(Path(root)/f'{i}.webp')
                Image.new('RGB',(240,160),(i*12,64,255-i*12)).save(p)
                w.meta[p]=info(p);w.state['paths'].append(p)
            w.generate();w.refresh();app.processEvents()
            assert len(w.plan())==20
            render(w.state,w.plan(),w.meta,3840,True).save(str(Path(root)/'test.jpg'))
            from motion import encode
            w.state.update(seconds=3,quality=0,footer=True)
            encode(w.state,w.plan(),w.meta,str(Path(root)/'test.mp4'))
            assert city((39.90,116.40))
            w.close()
        sys.exit(0)
    w=Window()
    area=app.primaryScreen().availableGeometry()
    w.resize(min(1360,area.width()-20),min(860,area.height()-50))
    if area.width()<1250 or area.height()<780:w.showMaximized()
    else:w.show()
    sys.exit(app.exec())


