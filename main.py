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
        except MemoryError:self.done.emit(None,'内存不足，请降低导出尺寸或视频清晰度后重试。')
        except PermissionError as e:self.done.emit(None,'文件被占用或目录不可写，请关闭正在使用该文件的程序，或另选保存目录。\n'+str(e))
        except Exception as e:self.done.emit(None,str(e) or type(e).__name__)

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
        elif not self.w.plan()[i]['lock'] and self.w.state.get('layout')!=8:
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
        if self.w.state.get('layout')==8:return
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
        self.exportFolder=button('打开文件夹',self.revealExport);self.exportFolder.hide()
        self.destinations={}
        self.lastFolder=None
        row(center,self.status,None,self.exportFolder,label('滚轮缩放   ·   Ctrl 拖动画布'))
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
        self.textTab=combo(['主标题','署名']);controls.addWidget(self.textTab)
        self.headingPane=QWidget();self.signPane=QWidget()
        controls.addWidget(self.headingPane);controls.addWidget(self.signPane);controls.addStretch()
        self.textTab.currentIndexChanged.connect(self.changeTextPanel)
        self.changeTextPanel(0)
        controls=layout(self.headingPane,space=8)
        self.titleEdit=QLineEdit();self.titleEdit.setMaxLength(60)
        self.titleEdit.setPlaceholderText('自定义标题 · 留空用年份')
        self.titleEdit.setToolTip('输入自定义标题或选择字体时，自动切换满版叠加。')
        self.titleEdit.editingFinished.connect(self.changeTitle)
        controls.addWidget(self.titleEdit)
        self.titleFace=combo(fonts)
        self.titleFace.activated.connect(lambda i:self.changeFont('title',i))
        row(controls,'字体',None,self.titleFace)
        selector('lines',['单行  2026','双行  20 / 26','竖排'],'格式')
        self.numbers={}
        def number(k,title,lo,hi,unit=' %'):
            c=spin(lo,hi,options[k],unit);self.numbers[k]=c
            c.setKeyboardTracking(False)
            c.valueChanged.connect(lambda v:self.setting(k,v,k in ('size','dx','dy','verticalMargin','topMargin')))
            row(controls,title,None,c)
            return c
        number('opacity','不透明度',0,100)
        number('size','大小',15,150)
        self.margins=QWidget();controls.addWidget(self.margins)
        titleControls=controls;controls=layout(self.margins,space=8)
        for k,name in [('verticalMargin','左右留白'),('topMargin','上下留白')]:
            margin=number(k,name,-1,47)
            margin.setSpecialValueText('自动')
            margin.setToolTip('以画布边长为基准，手动留白优先于大小。设为 -1 恢复自动。')
        self.autoMargin=button('恢复自动留白',self.resetMargins)
        controls.addWidget(self.autoMargin)
        controls=titleControls
        number('dx','水平位置',-100,100)
        number('dy','垂直位置',-100,100)
        number('stroke','描边',0,12,' ‰')
        self.ink=button('',lambda:self.chooseColor('ink'));self.ink.setFixedWidth(86)
        row(controls,'描边颜色',None,self.ink)
        selector('style',styles,'文字材质')
        self.solid=button('选择纯色',lambda:self.chooseColor('solid'))
        controls.addWidget(self.solid)
        self.editGradient=button('设置渐变色',lambda:self.tabs.setCurrentIndex(2))
        controls.addWidget(self.editGradient)
        controls=layout(self.signPane,space=8)
        self.signEnabled=QCheckBox('显示署名');controls.addWidget(self.signEnabled)
        self.signEnabled.clicked.connect(lambda flag:self.setting('signEnabled',flag))
        self.signEdit=QLineEdit();self.signEdit.setPlaceholderText('在标题下方添加署名')
        self.signEdit.setMaxLength(60);self.signEdit.editingFinished.connect(self.changeSignature)
        controls.addWidget(self.signEdit)
        self.signFace=combo(['默认']+fonts[1:])
        self.signFace.activated.connect(lambda i:self.changeFont('sign',i))
        row(controls,'字体',None,self.signFace)
        number('signSize','大小',1,35)
        number('signOpacity','不透明度',0,100)
        number('signX','水平偏移',-100,100)
        number('signY','垂直偏移',-100,100)
        selector('signFill',['纯色','水平渐变','垂直渐变'],'填充')
        self.signColor=button('',lambda:self.chooseColor('signColor'))
        self.signEnd=button('',lambda:self.chooseColor('signEnd'))
        row(controls,'颜色',self.signColor,self.signEnd)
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
    def resetMargins(self):
        s=self.state
        regen=not full_page(s,len(s['paths']))
        if regen and not self.unlockOK():return
        self.remember();s.update(verticalMargin=-1,topMargin=-1)
        if regen:self.generate()
        self.refresh()
    def changeTextPanel(self,i):
        self.headingPane.setVisible(i==0);self.signPane.setVisible(i==1)
    def changeTitle(self):
        text=self.titleEdit.text().strip()
        old=self.state['title'] if self.state['layout']==6 else ''
        if text!=old:
            previous=self.state['titleFont'] if self.state['layout']==6 else 0
            face=(previous or 1) if text else 0
            self.applyTitle(title=text,titleFont=face)
    def applyTitle(self,**values):
        s=self.state
        if s['layout']!=6 and not full_page(s,len(s['paths'])):
            if not self.unlockOK():return self.refresh(False)
            regen=True
        else:regen=False
        self.remember()
        if s['layout']!=6:s['title']='';s['titleFont']=0
        s.update(layout=6,**values)
        if regen:self.generate()
        self.refresh()
    def changeSignature(self):
        text=self.signEdit.text().strip()
        if text==self.state['signature']:return
        self.remember();self.state.update(signature=text,signEnabled=bool(text));self.refresh()
    def changeFont(self,prefix,which):
        values={prefix+'Font':which}
        if which==6:
            p=QFileDialog.getOpenFileName(self,'选择字体','','字体 (*.ttf *.otf *.ttc)')[0]
            if not p:return self.refresh(False,False)
            try:ImageFont.truetype(p,48)
            except Exception:
                self.message('无法读取字体，请选择其他 TTF 或 OTF 文件。')
                return self.refresh(False,False)
            values[prefix+'FontPath']=p
        if prefix=='title':
            if which==0:
                if self.state['layout']!=6:return
                # Template digits always track the year field, even when the
                # previous custom text happened to be the same four digits.
                values['title']=''
                if not self.state['title'] and self.state['titleFont']==0:return
            self.applyTitle(**values)
        else:
            self.remember();self.state.update(**values);self.refresh()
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
        s=self.state;n=len(s['paths']);colorwall_mode=s['layout']==8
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
        self.ink.setEnabled(bool(s['stroke']) and s['layout'] in (0,6,8));paint(self.ink,[s['ink']])
        self.tabs.setTabEnabled(1,s['layout']!=7)
        self.coverBtn.setVisible(s['layout']==3)
        overlay=s['layout'] in (0,6,8)
        self.solid.setVisible(overlay and s['style']==11)
        self.editGradient.setVisible(overlay and s['style'] not in (3,4,5,11))
        self.solid.setStyleSheet('background:'+s['solid']+';color:'+('#111111' if QColor(s['solid']).lightness()>128 else '#ffffff'))
        self.selectors['pattern'].setEnabled(s['layout'] in (0,6,7) and not colorwall_mode)
        self.numbers['stroke'].setEnabled(overlay)
        self.sides.setEnabled(s['layout']!=7 and not s['lines'])
        self.sides.setToolTip('双行或竖排请在「文字」里调整左右和上下留白。' if s['lines'] else '')
        title=s['title'] if s['layout']==6 else ''
        self.titleEdit.setText(title);self.signEdit.setText(s['signature'])
        self.titleFace.setCurrentIndex(s['titleFont'] if s['layout']==6 else 0)
        self.titleEdit.setEnabled(not colorwall_mode);self.titleFace.setEnabled(not colorwall_mode)
        self.signFace.setCurrentIndex(s['signFont'])
        for key,c in [('title',self.titleFace),('sign',self.signFace)]:
            path=s[key+'FontPath']
            c.setItemText(6,'本地 · '+Path(path).stem[:6] if path else fonts[6])
            c.setToolTip(path if path and c.currentIndex()==6 else '')
        self.numbers['opacity'].setEnabled(overlay)
        self.margins.setVisible(bool(s['lines']))
        self.autoMargin.setVisible(max(s['verticalMargin'],s['topMargin'])>=0)
        self.numbers['size'].setEnabled(not s['lines'] or min(s['verticalMargin'],s['topMargin'])<0)
        self.signEnabled.setChecked(s['signEnabled'])
        self.signEnd.setVisible(bool(s['signFill']))
        paint(self.signColor,[s['signColor']]);paint(self.signEnd,[s['signEnd']])
        text=title or s['year']
        self.selectors['lines'].setItemText(0,'单行' if title else '单行  '+text)
        self.selectors['lines'].setItemText(1,'双行' if title else '双行  '+text[:2]+' / '+text[2:])
        self.ratio.setItemText(7,'智能适配' if not n or s['canvas']!=7 else f"智能适配  {s['adaptive']:.2f} ∶ 1")
        self.regions.setVisible((s['layout']==4 or s['mode']==14) and not colorwall_mode)
        self.regions.setEnabled(bool(n) and not colorwall_mode)
        self.mode.setToolTip('时间相关排版优先使用拍摄时间，缺失时使用文件修改时间')
        self.selectors['style'].setEnabled(overlay)
        # 色阶九宫格自己负责色序和格子；这些旧排序/补边控件不参与它的渲染。
        self.mode.setEnabled(not colorwall_mode);self.repeat.setEnabled(not colorwall_mode)
        self.extend.setEnabled(not colorwall_mode);self.stretch.setEnabled(not colorwall_mode)
        self.gap.setEnabled(not colorwall_mode);self.coverBtn.setEnabled(not colorwall_mode)
        self.mode.setToolTip('色阶九宫格固定按冷蓝到暖红排列' if colorwall_mode else '时间相关排版优先使用拍摄时间，缺失时使用文件修改时间')
        for key in ('tone','animation','quality'):
            self.selectors[key].setEnabled(not colorwall_mode)
        for widget in (self.power,self.bg,self.caption,self.duration):
            widget.setEnabled(not colorwall_mode)
        self.footer.setChecked(s['footer']);self.portrait.setChecked(s['portrait']);self.caption.setText(s['caption'])
        self.footer.setEnabled(not colorwall_mode)
        self.audioLabel.setText(Path(s['music']).name if s['music'] else '无背景音乐')
        self.previewBtn.setEnabled(bool(self.plan()) and not colorwall_mode);self.movieBtn.setEnabled(bool(self.plan()) and not colorwall_mode)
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
        self.manage.setEnabled(bool(n));self.reflow.setEnabled(bool(n) and not colorwall_mode);self.export.setEnabled(bool(self.plan()))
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
        elif colorwall_mode:
            hint=f'色阶九宫格 · {len(self.plan())} 张照片自动分成 {min(9,len(self.plan()))} 组   ·   拖动换位已关闭'
        elif s['pattern']==2 and s['layout'] in (0,6,7):hint='右键设为主图   ·   拖动换位'
        else:hint='拖动换位   ·   双击调整   ·   右键更多'
        self.status.setText(hint)
        if save:self.write(self.auto)
    def canvasChoice(self,i):
        s=self.state
        if s['layout']==8 and i not in (1,2):
            self.refresh(False)
            return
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
        # Only the layout picker's activation means "show template digits".
        # Editing text calls applyTitle directly. Restoring state never calls setting.
        if k=='layout' and v==8:
            if self.state['layout']==8:return
            if not self.unlockOK():return self.refresh(False)
            self.remember();s=self.state
            s.update(layout=8,title='',titleFont=0,titleFontPath='',footer=False,pattern=0)
            if s['canvas'] not in (1,2):s['canvas']=1
            s['year']='2026'
            self.generate();self.refresh()
            return
        if k=='layout' and v==6:
            s=self.state
            if s['layout']==6 and not (s['title'] or s['titleFont'] or s['titleFontPath']):return
            return self.applyTitle(title='',titleFont=0,titleFontPath='')
        if k=='footer' and self.state['canvas']:regen=True
        if k in ('lines','dx','dy','size','sides','year','verticalMargin','topMargin'):
            n=len(self.state['paths'])
            if full_page(self.state,n) and full_page(dict(self.state,**{k:v}),n):regen=False
        if self.state[k]==v:return
        if k=='canvas' and self.state['layout']==8 and v not in (1,2):
            self.refresh(False)
            return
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
        if self.state['layout']==8:
            menu.addAction('替换照片',lambda:self.replace(i))
            menu.addAction('移除照片',lambda:self.remove([s['p']]))
            menu.exec(pos)
            return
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
    def runjob(self,title,fn,callback,retry=None):
        if self.job:return
        self.status.setText(title);self.centralWidget().setDisabled(True);self.setAcceptDrops(False)
        job=self.job=Job(self);job.fn=fn
        def end(result,error):
            job.wait();self.job=None;job.deleteLater()
            self.centralWidget().setEnabled(True);self.setAcceptDrops(True)
            if error:
                self.status.setText('导出失败' if retry else '操作失败')
                if retry:
                    dlg=QMessageBox(QMessageBox.Warning,'导出失败',error,parent=self)
                    dlg.setTextFormat(Qt.PlainText)
                    again=dlg.addButton('调整后重试',QMessageBox.AcceptRole)
                    dlg.addButton('关闭',QMessageBox.RejectRole)
                    dlg.exec()
                    if dlg.clickedButton()==again:QTimer.singleShot(0,retry)
                else:self.message(error)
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
        if self.state['layout']==8:self.generate()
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
            limits={'signFont':(0,9),'titleFont':(0,9),'signOpacity':(0,100),'opacity':(0,100),'signSize':(1,35),'signX':(-100,100),'signY':(-100,100),'signFill':(0,2),'verticalMargin':(-1,47),'topMargin':(-1,47)}
            for k,(lo,hi) in limits.items():
                if type(s[k]) is not int or not lo<=s[k]<=hi:raise ValueError('无效文字参数')
            for k,n in [('title',60),('signature',60)]:
                if not isinstance(s[k],str) or len(s[k])>n:raise ValueError('无效标题或署名')
            # 2.1.0 used font 0 as implicit bold when a title was present.
            if s['title'].strip() and not s['titleFont']:s['titleFont']=1
            for k in ['signColor','signEnd']:
                if not isinstance(s[k],str) or not QColor.isValidColorName(s[k]):raise ValueError('无效署名颜色')
            for k in ['title','sign']:
                if s[k+'Font']==6:
                    path=Path(s[k+'FontPath'])
                    if not path.is_file() or path.suffix.lower() not in ('.ttf','.otf','.ttc'):
                        self.message('找不到本地字体，将改用黑体。可在「文字」里重新选择。')
                        s[k+'Font']=1;s[k+'FontPath']=''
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
        if s.get('layout')==8:return self.message('色阶九宫格用来导出一张静态横图，动画和视频请切回其他排版。')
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
    def exportDir(self,kind):
        path=self.destinations.get(kind) or QStandardPaths.writableLocation(kind)
        return Path(path) if path and Path(path).is_dir() else Path.home()
    def revealExport(self):
        if self.lastFolder and not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.lastFolder))):
            self.message('请在资源管理器中打开 '+str(self.lastFolder))
    def exported(self,paths,kind):
        dest=Path(paths[-1]).absolute()
        self.lastFolder=dest.parent
        self.destinations[kind]=self.lastFolder
        self.exportFolder.setToolTip(str(self.lastFolder));self.exportFolder.show()
        self.status.setText('已导出 '+(str(dest) if len(paths)==1 else f'{len(paths)} 张图片至 {dest.parent}'))
    def prepareExport(self,paths,video=False):
        s=self.state
        sources=set(s['paths'])
        if s.get('cover') and s['layout']==3:sources.add(s['cover'])
        if video and s.get('music'):sources.add(s['music'])
        try:
            protected={os.path.normcase(os.path.realpath(p)) for p in sources}
            for key in ('title','sign'):
                protected.add(os.path.normcase(os.path.realpath(font_source(s,key))))
            for p in paths:
                if os.path.normcase(os.path.realpath(p)) in protected:raise ValueError('请另选文件名，避免覆盖素材。')
            missing=[p for p in sources if not Path(p).is_file()]
            if missing:raise ValueError('素材已移动或删除，请先恢复或替换。\n'+'\n'.join(missing[:5]))
            changed=[p for p in s['paths'] if os.stat(p).st_mtime_ns!=self.meta[p]['m']]
            if changed:
                if not self.ask(f'{len(changed)} 张原图已更新，是否保留排版并使用最新文件？'):return False
                self.meta.update({p:info(p) for p in changed});self.refresh()
        except Exception as e:
            self.message(str(e));return False
        self.exportFolder.hide()
        return True
    def movie(self):
        from motion import encode
        s=self.state
        if s.get('layout')==8:return self.message('色阶九宫格用来导出一张静态横图，动画和视频请切回其他排版。')
        if s['animation']==6 and not s['music']:return self.message('请先选择音乐')
        kind=QStandardPaths.MoviesLocation
        p=QFileDialog.getSaveFileName(self,'导出视频',str(self.exportDir(kind)/(s['year']+' 年度照片墙.mp4')),'视频 (*.mp4)')[0]
        if not p or not self.prepareExport([p],True):return
        self.runjob('正在制作视频…',lambda:encode(s,self.plan(),self.meta,p,self.progress.emit),lambda p:self.exported([p],kind),self.movie)
    def output(self):
        dlg=QDialog(self);dlg.setWindowTitle('导出图片');l=layout(dlg,margin=20,space=14)
        colorwall_mode=self.state['layout']==8
        size=combo(['原始尺寸','4K','8K','自定义']);width=spin(160,board.preview_width(self.state,12000),board.preview_width(self.state,W),' px');height=label('');fmt=combo(['PNG','JPG']);quality=spin(1,100,95,' %')
        batch=QCheckBox('批量导出三套方案')
        batch.setEnabled(not colorwall_mode)
        if colorwall_mode:batch.setToolTip('色阶九宫格只导出一张成品图')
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
        kind=QStandardPaths.PicturesLocation
        if batch.isChecked():
            folder=QFileDialog.getExistingDirectory(self,'批量导出',str(self.exportDir(kind)))
            if not folder:return
            stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            jobs=[(plan,str(Path(folder)/f"{self.state['year']}_{stamp}_方案{i+1}.{ext}")) for i,plan in enumerate(self.state['plans'])]
        else:
            default_name=self.state['year']+(' 色阶九宫格' if colorwall_mode else ' 年度总结')+'.'+ext
            path=QFileDialog.getSaveFileName(self,'导出图片',str(self.exportDir(kind)/default_name),ext.upper()+' (*.'+ext+')')[0]
            if not path:return
            jobs=[(self.plan(),path)]
        paths=[path for _,path in jobs]
        if not self.prepareExport(paths):return
        def work():
            for i,(plan,path) in enumerate(jobs):
                try:
                    with pending_export(path) as tmp, render(self.state,plan,self.meta,w,True) as im:
                        im.save(tmp,'PNG' if ext=='png' else 'JPEG',quality=q,subsampling=0,compress_level=4)
                except Exception as e:
                    if i:raise OSError(f'已导出 {i} 张至 {Path(path).parent}，后续导出失败。\n{e}') from e
                    raise
            return paths
        self.runjob('正在从原图导出…',work,lambda files:self.exported(files,kind),self.output)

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
            for k in (7,8,9):
                assert Path(font_source(dict(titleFont=k),'title')).stat().st_size>100000
                w.state.update(layout=6,title='摄影总结',titleFont=k,opacity=80,signature='猫吃鱼',signEnabled=True,signFont=9,signFill=1)
                w.refresh()
            assert w.titleFace.itemText(0)=='模板数字' and not w.titleFace.view().isRowHidden(0)
            saved=copy.deepcopy(w.state)
            w.titleFace.activated.emit(0)
            assert w.state==dict(saved,title='',titleFont=0)
            assert w.titleEdit.text()==''
            w.titleEdit.setText('2026');w.titleEdit.editingFinished.emit()
            assert w.state['titleFont']==1
            w.titleFace.activated.emit(0)
            assert w.state==dict(saved,title='',titleFont=0)
            w.selectors['layout'].activated.emit(7)
            w.state.update(title='摄影总结',titleFont=7,titleFontPath='old.ttf')
            previous=copy.deepcopy(w.state)
            w.selectors['layout'].activated.emit(6)
            assert w.state==dict(previous,layout=6,title='',titleFont=0,titleFontPath='')
            w.undo.click();assert w.state==previous
            w.redo.click();assert w.titleFace.currentIndex()==0 and not w.titleEdit.text()
            w.state.update(seconds=3,quality=0,footer=True)
            encode(w.state,w.plan(),w.meta,str(Path(root)/'test.mp4'))
            w.selectors['layout'].activated.emit(8)
            assert w.state['layout']==8 and w.state['canvas']==1 and w.state['year']=='2026' and not w.state['footer']
            assert len(w.plan())==20 and render(w.state,w.plan(),w.meta,640,False).size==(640,360)
            w.canvasChoice(2)
            assert w.state['canvas']==2 and render(w.state,w.plan(),w.meta,640,False).size==(640,480)
            w.canvasChoice(0)
            assert w.state['canvas']==2
            assert city((39.90,116.40))
            w.close()
        sys.exit(0)
    w=Window()
    area=app.primaryScreen().availableGeometry()
    w.resize(min(1360,area.width()-20),min(860,area.height()-50))
    if area.width()<1250 or area.height()<780:w.showMaximized()
    else:w.show()
    sys.exit(app.exec())
