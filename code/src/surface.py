"""Local command center and composited microphone surface."""
from math import sin,cos,pi
import ctypes
from pathlib import Path
from PySide6.QtCore import Qt,QRectF,QPointF,QTimer,QSettings
from PySide6.QtGui import (QPainter,QPainterPath,QPen,QColor,QLinearGradient,QRadialGradient,
                            QPixmap)
from PySide6.QtWidgets import (QWidget,QFrame,QLabel,QPushButton,QHBoxLayout,QVBoxLayout,
                                QComboBox,QStackedWidget,QCheckBox,QButtonGroup,QApplication)
from residency import pool

MINT='#7cf2d1'
def paint_wave(p,x,y,width,height,phase,level=1,lines=28):
    brush=QLinearGradient(x,0,x+width,0)
    for pos,color in [(0,'#1dbec1'),(.34,'#72ffdb'),(.64,'#65bbff'),(1,'#a788ff')]:
        brush.setColorAt(pos,QColor(color))
    p.setBrush(Qt.NoBrush)
    for i in range(lines):
        f=i/max(1,lines-1)
        path=QPainterPath()
        for j in range(101):
            u=j/100
            a=sin(pi*u)**1.25
            z=(sin(9*u+3.1*f+phase)*.58+cos(15*u-2.7*f-phase*.68)*.28
               +sin(5*u+phase*.5)*.24)
            py=y+height*a*(z*level+(f-.5)*.27)
            (path.lineTo if j else path.moveTo)(x+u*width,py)
        p.setOpacity(.18+.65*(1-f)**2)
        p.setPen(QPen(brush,1.3 if i==0 else .8))
        p.drawPath(path)
    p.setOpacity(1)

class Ribbon(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.setFixedSize(114,29)
        self.level=0
        self.listening=False
        self.phase=0
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)

    def showEvent(self,event):
        self.timer.start(33)

    def hideEvent(self,event):
        self.timer.stop()

    def tick(self):
        session=self.window().session
        self.listening=bool(session and not session.done.is_set() and not session.cancel.is_set())
        volume=getattr(session,'level',0) if self.listening else 0
        target=min(1,(volume/1550)**.55)
        self.level+=(target-self.level)*(.42 if target>self.level else .13)
        self.phase+=.082+self.level*.07
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        paint_wave(p,0,14.5,114,12,self.phase,.33+.65*self.level,8)
        p.end()

def paint_panel(panel):
    p=QPainter(panel)
    p.setRenderHint(QPainter.Antialiasing)
    p.setCompositionMode(QPainter.CompositionMode_Source)
    p.fillRect(panel.rect(),Qt.transparent)
    p.setCompositionMode(QPainter.CompositionMode_SourceOver)
    r=QRectF(panel.rect()).adjusted(13,10,-13,-16)
    p.setPen(Qt.NoPen)
    for i in range(12,0,-1):
        p.setBrush(QColor(3,8,19,round(16*(1-i/13))))
        p.drawRoundedRect(r.adjusted(-i,4-i,i,4+i),23+i,23+i)
    g=QLinearGradient(r.topLeft(),r.bottomRight())
    g.setColorAt(0,QColor(19,37,44,250))
    g.setColorAt(.5,QColor(17,24,37,251))
    g.setColorAt(1,QColor(30,27,50,250))
    rim=QLinearGradient(r.topLeft(),r.bottomRight())
    rim.setColorAt(0,QColor(134,252,223,150))
    rim.setColorAt(.55,QColor(160,194,228,48))
    rim.setColorAt(1,QColor(168,151,248,135))
    p.setPen(QPen(rim,1))
    p.setBrush(g)
    p.drawRoundedRect(r,23,23)
    p.end()

def label(text,name=''):
    w=QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    return w

def box(host=None,vertical=False,m=0,gap=10):
    layout=(QVBoxLayout if vertical else QHBoxLayout)(host)
    layout.setContentsMargins(m,m,m,m)
    layout.setSpacing(gap)
    return layout

class Banner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(208)
        self.phase=0
        self.cache=None
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.step)

    def step(self):
        self.phase+=.044
        self.cache=None
        self.update()

    def paintEvent(self,event):
        if self.cache is None or self.cache.size().width()!=round(self.width()*self.devicePixelRatioF()):
            d=self.devicePixelRatioF()
            self.cache=QPixmap(round(self.width()*d),round(self.height()*d))
            self.cache.setDevicePixelRatio(d)
            self.cache.fill(Qt.transparent)
            p=QPainter(self.cache)
            p.setRenderHint(QPainter.Antialiasing)
            r=QRectF(self.rect()).adjusted(.7,.7,-.7,-.7)
            path=QPainterPath()
            path.addRoundedRect(r,22,22)
            p.setClipPath(path)
            g=QLinearGradient(r.topLeft(),r.topRight())
            for stop,color in [(0,'#15262e'),(.48,'#13232e'),(1,'#211d39')]:
                g.setColorAt(stop,QColor(color))
            p.fillPath(path,g)
            w=self.width()
            for u,y,c in [(.65,74,'#2cb598'),(.91,150,'#845afa')]:
                glow=QRadialGradient(w*u,y,160)
                color=QColor(c)
                color.setAlpha(63)
                glow.setColorAt(0,color)
                color.setAlpha(0)
                glow.setColorAt(1,color)
                p.fillRect(r,glow)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(195,229,255,37))
            for x in range(int(.53*w),w,16):
                for y in range(9,203,16):
                    p.drawEllipse(QPointF(x,y),.8,.8)
            paint_wave(p,w*.46,105,w*.61,94,self.phase+.35,1,39)
            p.setBrush(Qt.NoBrush)
            p.setPen(QColor('#344453'))
            p.drawPath(path)
            p.end()
        p=QPainter(self)
        p.drawPixmap(0,0,self.cache)
        p.end()

class Switch(QCheckBox):
    def __init__(self):
        super().__init__()
        self.setFixedSize(44,26)
        self.setCursor(Qt.PointingHandCursor)
    def hitButton(self,pos):
        return self.rect().contains(pos)
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor('#e4faff') if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor(MINT if self.isChecked() else '#3a4456'))
        p.drawRoundedRect(1,1,42,24,12,12)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#0d2421' if self.isChecked() else '#e4ebf6'))
        p.drawEllipse(22 if self.isChecked() else 5,5,16,16)
        p.end()

CSS="""
QWidget {font-family:'Segoe UI'; font-size:14px; color:#f0f4fc; background:transparent}
QWidget#shell {background:#0d121b}
QFrame#section {background:#151d29; border:1px solid #263142; border-radius:17px}
QLabel#brand {font-size:23px;font-weight:700}
QLabel#headline {font-size:30px;font-weight:650}
QLabel#title {font-size:17px;font-weight:600}
QLabel#muted {color:#a7b5ca;font-size:13px}
QLabel#accent {color:#81efd2;font-size:12px; font-weight:650;letter-spacing:1.6px}
QLabel#value {color:#85ecd2;font-weight:600}
QLabel#key {padding:4px 10px;background:#1f2938;border:1px solid #38445a;border-radius:7px;font-size:13px;font-weight:600}
QPushButton, QComboBox {background:#222e40;border:1px solid #334056;border-radius:10px;padding:8px 16px;font-weight:550}
QPushButton:hover,QComboBox:hover {background:#2c3b50}
QPushButton:pressed {background:#394b62}
QPushButton:disabled {color:#94a1b6}
QPushButton#primary {background:#80efd1; color:#072820;border:0;padding:10px 20px;font-weight:650}
QPushButton#primary:hover {background:#acffe6}
QPushButton#primary:disabled {background:#41685f;color:#cae3dc}
QPushButton#nav {background:transparent;color:#aab7ca;border:0}
QPushButton#nav:hover {color:white}
QPushButton#nav:checked {background:#212e3f;color:#f1f7ff}
QComboBox {min-width:215px;padding-right:25px}
QComboBox::drop-down {width:23px;border:0}
QComboBox QAbstractItemView {background:#1b2737; color:white;selection-background-color:#335268;outline:0}
"""
def button(title,slot,name=''):
    b=QPushButton(title)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(slot)
    return b

def card():
    frame=QFrame()
    frame.setObjectName('section')
    layout=box(frame,True,19,10)
    return frame,layout

def row(layout,title,widget,subtitle=''):
    line=box()
    words=box(None,True,0,2)
    words.addWidget(label(title))
    if subtitle:
        words.addWidget(label(subtitle,'muted'))
    line.addLayout(words)
    line.addStretch()
    line.addWidget(widget)
    layout.addLayout(line)

class Choice(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor('#9aafc9'),1.6,Qt.SolidLine,Qt.RoundCap))
        x,y=self.width()-17,self.height()/2
        p.drawLine(QPointF(x-4,y-2),QPointF(x,y+2))
        p.drawLine(QPointF(x,y+2),QPointF(x+4,y-2))
        p.end()

from PySide6.QtWidgets import QScrollArea,QProgressBar
from preferences import (Prefs,read,save,key_name,F8,COPILOT,planners,vision_models,finals,
                         languages,LABELS,VISION,ASR)
from dataclasses import replace
from health import memory
from audio import inputs

class Home(QWidget):
    def __init__(self,panel,settings=None):
        super().__init__()
        self.panel=panel
        self.settings=settings or QSettings(str(Path(__file__).resolve().parents[1]/'.local/preferences.ini'),QSettings.IniFormat)
        p,warning=read(self.settings)
        panel.paused=bool(warning)
        if panel.paused:
            panel.pause_action.setChecked(True)
        elif not panel.bind(p):
            p=replace(p,reserve=False)
            warning='Сочетание занято. Клавиша также поступает в активное приложение.'
        panel.adopt(p)
        pool.configure(p)
        if not warning:
            try:
                save(self.settings,p)
            except Exception:
                warning='Не удалось сохранить параметры'
        self.setWindowTitle('Imperio 0.1 Alpha')
        self.setWindowIcon(panel.tray.icon())
        self.setObjectName('shell')
        self.setStyleSheet(CSS+"""
        QScrollArea {border:0}
        QScrollBar:vertical {background:#151d29;width:8px}
        QScrollBar::handle:vertical {background:#344359;border-radius:4px;min-height:35px}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
        QProgressBar {background:#263449;border:none;border-radius:4px}
        QProgressBar::chunk {background:#7cf2d1;border-radius:4px}
        QLabel#metric {font-size:26px;font-weight:650;color:#ecf5ff}
        QLabel#version {font-size:11px;color:#90b3d6;background:#1a293b;border-radius:6px;padding:4px 8px;font-weight:600}
        QPushButton#tab {padding:6px 12px;border:0;background:transparent;color:#9eb0ca}
        QPushButton#tab:checked {background:#254143;color:#91ffe0}
        QPushButton#tab:hover {background:#243446}
        """)
        area=QApplication.primaryScreen().availableGeometry()
        self.setMinimumSize(min(area.width()-16,810),min(area.height()-45,570))
        self.resize(min(900,area.width()-16),min(664,area.height()-45))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(self.winId())),20,
                                                   ctypes.byref(ctypes.c_int(1)),4)
        outer=box(self,True,23,15)
        header=box()
        logo=label('')
        logo.setPixmap(panel.tray.icon().pixmap(38,38))
        header.addWidget(logo)
        header.addWidget(label('Imperio','brand'))
        header.addWidget(label('0.1   ALPHA','version'))
        header.addStretch()
        self.pages=QStackedWidget()
        self.group=QButtonGroup(self)
        for i,name in enumerate(('Главная','Настройки','Диагностика')):
            b=button(name,lambda _,j=i:self.go(j),'nav')
            b.setCheckable(True)
            self.group.addButton(b,i)
            header.addWidget(b)
        outer.addLayout(header)
        outer.addWidget(self.pages,1)
        main=QWidget()
        self.pages.addWidget(main)
        body=box(main,True,0,15)
        self.banner=Banner()
        body.addWidget(self.banner)
        hero=box(self.banner,True,24,5)
        self.tag=label('●  ЛОКАЛЬНЫЙ АССИСТЕНТ','accent')
        self.head=label('Запускаем Imperio','headline')
        self.sub=label('Распознавание речи','muted')
        hero.addWidget(self.tag)
        hero.addWidget(self.head)
        hero.addWidget(self.sub)
        hero.addStretch()
        actions=box()
        self.warm=button('Прогреть ИИ',self.prepare,'primary')
        self.pause=button('Пауза',panel.pause_action.toggle)
        actions.addWidget(self.warm)
        actions.addWidget(self.pause)
        actions.addStretch()
        hero.addLayout(actions)
        cards=box(None,False,0,15)
        body.addLayout(cards,1)
        mic,ml=card()
        cards.addWidget(mic,5)
        ml.addWidget(label('Голосовой ввод','title'))
        self.hot=label('','metric')
        self.hotnote=label('','muted')
        self.mic=label('','value')
        self.device=label('','muted')
        ml.addWidget(self.hot)
        ml.addWidget(self.hotnote)
        row(ml,'Микрофон',self.mic)
        ml.addWidget(self.device)
        ml.addStretch()
        ml.addWidget(button('Проверить микрофон',lambda:self.go(1,1)))
        models,il=card()
        cards.addWidget(models,6)
        il.addWidget(label('Локальные модели','title'))
        self.speech=label('','value')
        self.engine=label('','value')
        self.model=label('','muted')
        self.compute=label('FastFlowLM  ·  запрос NPU, ASR на CPU','muted')
        self.compute.setToolTip('FLM сообщает о блокировке NPU. Размещение отдельных операций не измеряется.')
        row(il,'Распознавание',self.speech)
        row(il,'Планирование',self.engine)
        il.addWidget(self.model)
        il.addWidget(self.compute)
        il.addStretch()
        self.unload=button('Выгрузить ИИ',panel.unload)
        il.addWidget(self.unload)
        self.warning=label(warning,'muted')
        self.warning.setVisible(bool(warning))
        body.addWidget(self.warning)
        footer=box()
        self.keytag=label('','key')
        footer.addWidget(self.keytag)
        self.keyhelp=label('Говорить','muted')
        footer.addWidget(self.keyhelp)
        footer.addSpacing(15)
        footer.addWidget(label('Esc','key'))
        footer.addWidget(label('Остановить','muted'))
        footer.addStretch()
        footer.addWidget(button('Свернуть в трей',self.hide,'nav'))
        outer.addLayout(footer)
        options,ol=card()
        self.pages.addWidget(options)
        self.sections=QStackedWidget()
        self.nav=QButtonGroup(self)
        strip=box()
        ol.addLayout(strip)
        for i,name in enumerate(('Клавиши','Микрофон и речь','Модели ИИ','Поведение')):
            b=button(name,lambda _,j=i:self.go(1,j),'tab')
            b.setCheckable(True)
            self.nav.addButton(b,i)
            strip.addWidget(b)
        strip.addStretch()
        ol.addWidget(self.sections,1)
        self.note_label=label('','muted')
        ol.addWidget(self.note_label)
        savebar=box()
        self.defaults=button('Рекомендуемые',lambda:self.populate(Prefs()))
        savebar.addWidget(self.defaults)
        savebar.addStretch()
        savebar.addWidget(button('Отменить правки',lambda:self.populate(panel.prefs),'nav'))
        self.apply=button('Применить',self.commit,'primary')
        savebar.addWidget(self.apply)
        ol.addLayout(savebar)
        self.fields={}
        def page():
            pane=QWidget()
            scroll=QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(pane)
            self.sections.addWidget(scroll)
            return box(pane,True,5,10)
        def select(layout,title,name,items,subtitle=''):
            control=Choice()
            control.setFixedWidth(302)
            for code,text in items.items():
                control.addItem(text,code)
            self.fields[name]=control
            control.setAccessibleName(title)
            row(layout,title,control,subtitle)
            return control
        def switch(layout,title,name,note=''):
            control=Switch()
            control.setAccessibleName(title)
            self.fields[name]=control
            row(layout,title,control,note)
            return control
        keys=page()
        self.activation=select(keys,'Активация','key',{(F8,0):'F8',(COPILOT,0):'Copilot / F23'})
        select(keys,'Разговор','toggle',{False:'Удерживать',True:'Одно нажатие для старта и остановки'})
        select(keys,'Дополнительная отмена','cancel',{i:('Только Esc' if i==27 else key_name(i)+' и Esc') for i in (27,117,118,120,121)})
        self.reserve=switch(keys,'Резервировать сочетание в Windows','reserve','Пока приложение активно. Не действует на Copilot.')
        def key_switch():
            if self.activation.currentData()==(COPILOT,0):
                self.reserve.setChecked(False)
                self.reserve.setEnabled(False)
            else:
                self.reserve.setEnabled(True)
        self.activation.currentIndexChanged.connect(key_switch)
        keybar=box()
        keybar.addWidget(button('Записать сочетание',lambda:panel.probe('record')))
        keybar.addWidget(button('Проверить без микрофона',lambda:panel.probe('check')))
        keybar.addStretch()
        keys.addLayout(keybar)
        self.key_note=label('Нажатие, повторы и отпускание · проверка длится 15 секунд','value')
        keys.addWidget(self.key_note)
        keys.addWidget(label('Copilot доступен после физической проверки. PowerToys и Wispr Flow могут перехватить сигнал.','muted'))
        keys.addStretch()
        sound=page()
        self.mics=select(sound,'Устройство ввода','mic',{'':'Системное по умолчанию'})
        self.lang=select(sound,'Язык и потоковая модель · CPU','lang',{k:{'ru':'Русский','en':'Английский','pl':'Польский'}[k]+' · Vosk '+v for k,v in languages().items()})
        select(sound,'Финальное распознавание · CPU INT8','final',finals())
        testbar=box()
        self.listen=button('Проверить микрофон',lambda:panel.test_audio())
        testbar.addWidget(self.listen)
        testbar.addWidget(button('Обновить устройства',lambda:self.refresh_inputs(True)))
        testbar.addStretch()
        sound.addLayout(testbar)
        self.meter=QProgressBar()
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(8)
        sound.addWidget(self.meter)
        self.test_result=label('Во время проверки команды отключены. Запись не сохраняется.','muted')
        self.test_result.setWordWrap(True)
        sound.addWidget(self.test_result)
        sound.addWidget(label('Проверка использует применённые настройки. До 30 секунд. Esc завершает без результата.','muted'))
        sound.addStretch()
        ai=page()
        select(ai,'Планирование · FastFlowLM','planner',planners(),'Профиль Ryzen AI. Выбор устройства задаёт движок.')
        select(ai,'Зрение · модель и движок','vision',vision_models(),'Gemma · NPU + CPU, Qwen3-VL · CPU по профилю AMD')
        select(ai,'Контекст FastFlowLM','context',{k:str(k)+' токенов' for k in (2048,4096,8192)})
        select(ai,'Выгружать после простоя','standby',{90:'90 секунд',300:'5 минут',900:'15 минут',0:'Оставлять в памяти'})
        self.startup=switch(ai,'Прогревать ИИ при запуске','warm')
        aibar=box()
        self.test_model=button('Проверить на примере',lambda:self.commit(test=True))
        aibar.addWidget(self.test_model)
        self.ram=label('','muted')
        aibar.addWidget(self.ram)
        aibar.addStretch()
        ai.addLayout(aibar)
        ai.addWidget(label('Для 24 ГБ рекомендуем 4B. Проверка 9B может занять минуту. AMD запускается отдельно.','muted'))
        ai.addStretch()
        policy=page()
        autonomy=select(policy,'Подтверждения','policy',{'balanced':'Для рискованных действий','direct':'Без подтверждений'})
        early=switch(policy,'Действовать во время речи','early','При удержании возможны необратимые действия. Esc останавливает дальнейшие шаги.')
        observe=switch(policy,'Наблюдать интерфейс уже во время речи','continuous','После записи проверка состояния обязательна.')
        images=switch(policy,'Локальные снимки для ответов','images')
        pixels=switch(policy,'Следить за изменениями изображения','pixels')
        switch(policy,'Учитывать прошлую команду при прерывании','follow')
        select(policy,'Лимит задачи','timeout',{v:str(v)+' с' for v in (45,90,130,240)})
        self.switches=[switch(policy,'Показывать оверлей сверху','top')]
        def compatible():
            direct=autonomy.currentData()=='direct'
            if direct:
                self.fields['toggle'].setCurrentIndex(0)
                observe.setChecked(True)
                early.setChecked(True)
            self.fields['toggle'].setEnabled(not direct)
            observe.setEnabled(not direct)
            early.setEnabled(not direct and observe.isChecked())
            pixels.setEnabled(images.isChecked() and observe.isChecked())
            if not pixels.isEnabled():
                pixels.setChecked(False)
        autonomy.currentIndexChanged.connect(compatible)
        observe.toggled.connect(compatible)
        images.toggled.connect(compatible)
        self.compatible=compatible
        policy.addStretch()
        diag,dl=card()
        self.pages.addWidget(diag)
        self.debug=Switch()
        self.debug.toggled.connect(panel.diag.enable)
        row(dl,'Диагностика одного запроса',self.debug,'В памяти до отключения. Копирование исключает текст и снимки.')
        self.details=label('','muted')
        self.details.setWordWrap(True)
        self.details.setAlignment(Qt.AlignTop)
        self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        dl.addWidget(self.details,1)
        self.copy=button('Скопировать обезличенный отчёт',self.copy_report)
        dl.addWidget(self.copy)
        self.legacy=Choice()
        for a in panel.modes.actions():
            self.legacy.addItem(a.text(),a.data())
        self.legacy.addItem('Только расшифровка','transcript')
        row(dl,'Лаборатория · до перезапуска',self.legacy,'Обычная работа — «Ассистент». Другие варианты экспериментальны.')
        def laboratory(index):
            plain=self.legacy.itemData(index)=='transcript'
            panel.free.setChecked(plain)
            if not plain:
                panel.modes.actions()[index].trigger()
            self.sync()
        self.legacy.activated.connect(laboratory)
        self.refresh_inputs(False)
        self.populate(p)
        self.note(warning or 'Изменения вступят в силу после применения')
        self.go(0)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.sync)
        self.timer.start(350)
        self.sync()

    def go(self,index,section=0):
        if self.panel.probing:
            self.panel.clear('cancel')
        if self.panel.session and self.panel.session.mode=='test' and (index,section)!=(1,1):
            self.panel.clear('cancel')
        self.pages.setCurrentIndex(index)
        self.group.button(index).setChecked(True)
        self.sections.setCurrentIndex(section)
        self.nav.button(section).setChecked(True)
        if not self.isVisible() and hasattr(self,'timer'):
            self.reveal()

    def note(self,text):
        self.note_label.setText(text)

    def set_key(self,code,mods):
        pair=(code,mods)
        if self.activation.findData(pair)<0:
            self.activation.addItem(key_name(*pair),pair)
        self.activation.setCurrentIndex(self.activation.findData(pair))

    def refresh_inputs(self,refresh):
        previous=self.mics.currentData() or ''
        self.mics.clear()
        self.mics.addItem('Системное по умолчанию','')
        self.input_list=[]
        try:
            self.input_list=inputs(refresh)
        except Exception:
            self.note('Не удалось получить устройства ввода')
        for _,name,_ in self.input_list:
            self.mics.addItem(name,name)
        if previous and self.mics.findData(previous)<0:
            self.mics.addItem('Отключено · '+previous,previous)
        self.mics.setCurrentIndex(max(0,self.mics.findData(previous)))

    def populate(self,p):
        for name,c in self.fields.items():
            val=getattr(p,name)
            if name=='key':
                self.set_key(p.key,p.mods)
            elif isinstance(c,Switch):
                c.setChecked(val)
            else:
                if name=='mic' and val and c.findData(val)<0:
                    c.addItem('Отключено · '+val,val)
                c.setCurrentIndex(c.findData(val))
        self.compatible()
        self.legacy.setCurrentIndex(self.legacy.findData('transcript' if self.panel.free.isChecked() else self.panel.modes.checkedAction().data()))
        self.note('Нажмите «Применить», чтобы сохранить выбор')

    def commit(self,checked=False,test=False):
        data={k:(c.isChecked() if isinstance(c,Switch) else c.currentData()) for k,c in self.fields.items()}
        if not data['key']:
            self.note('Выберите клавишу')
            return
        data['key'],data['mods']=data['key']
        self.panel.apply_settings(Prefs(**data),test)

    def copy_report(self):
        if self.panel.diag.enabled and self.panel.diag.report:
            QApplication.clipboard().setText(self.panel.diag.report)
            self.copy.setText('Скопировано')

    def prepare(self):
        if self.panel.model:
            self.panel.prime()
        else:
            self.panel.load(self.panel.prefs.lang)
        self.sync()

    def sync(self):
        p=self.panel
        a=p.prefs
        engine=pool.engine
        warm=bool(engine and engine.proc.poll() is None and pool.revision and not p.warming)
        opened=bool(p.session and p.session.opened)
        testing=bool(p.session and p.session.mode=='test')
        busy=p.changing or p.warming
        device=next((name for _,name,default in self.input_list if (a.mic==name if a.mic else default)),'')
        head,note='Готов к работе','Перейдите в нужное окно и '+('нажмите ' if a.toggle else 'удерживайте ')+a.shortcut
        if p.paused:
            head,note='На паузе','Микрофон отключён'
        elif p.changing:
            head,note='Проверяем настройки','Загрузка локальной модели'
        elif not p.model:
            head,note=('Ошибка запуска','Проверьте речевую модель') if p.load_failed else ('Запускаем Imperio','Загружаем распознавание речи')
        elif not device:
            head,note='Нет микрофона','Обновите список устройств в настройках'
        elif opened:
            head,note='Слушаю',p.hint()
        elif p.warming:
            head,note='Прогреваем ИИ','Готовим локальные модели речи и управления'
        elif not warm:
            head,note=('Ошибка прогрева','Повторите запуск модели') if p.warm_failed else ('Голосовой ввод готов','ИИ загрузится при первом запросе')
        self.head.setText(head)
        self.sub.setText(note)
        self.hot.setText(a.shortcut)
        self.keytag.setText(a.shortcut)
        self.hotnote.setText('Нажмите повторно для завершения' if a.toggle else 'Удерживайте, пока говорите')
        self.keyhelp.setText('Начать и закончить' if a.toggle else 'Удерживать для речи')
        self.device.setText(self.device.fontMetrics().elidedText(device or 'Устройство не найдено',Qt.ElideRight,312))
        self.pause.setText('Продолжить' if p.paused else 'Пауза')
        self.warm.setText('Повторить запуск' if p.load_failed else 'Подготовка…' if busy else 'ИИ прогрет' if warm else 'Прогреть ИИ')
        self.warm.setEnabled(not p.paused and not busy and not p.session and (p.load_failed or bool(p.model and not warm)))
        self.unload.setEnabled(bool(engine or pool.revision) and not busy)
        self.speech.setText('Готово' if p.model else 'Ошибка' if p.load_failed else 'Загрузка')
        self.engine.setText('Прогрев' if busy else 'Готов' if warm else 'Выгружен')
        lock=bool(warm and getattr(engine,'npu_lock',False))
        self.compute.setText('FastFlowLM · '+('получен доступ к NPU' if lock else 'профиль NPU')+'   /   речь · CPU')
        self.model.setText(LABELS[a.planner]+'    /    '+ASR[a.final]+'    /    '+a.lang.upper())
        self.mic.setText('Слушаю' if opened else 'Выключен')
        lab=p.free.isChecked() or p.modes.checkedAction().data()!='live'
        self.tag.setText('●  ЛАБОРАТОРИЯ   /   '+self.legacy.currentText() if lab else '●  БЕЗ ПОДТВЕРЖДЕНИЙ' if a.policy=='direct' else '●  ЛОКАЛЬНЫЙ АССИСТЕНТ')
        if self.isVisible() and self.pages.currentIndex()==1 and self.sections.currentIndex()==2:
            self.ram.setText(f'ОЗУ процессов · {memory()} МБ   /   {self.engine.text()}')
        for b in (self.apply,self.test_model,self.defaults):
            b.setEnabled(not busy and not p.session)
        self.listen.setEnabled(bool(p.model and not p.paused and not p.changing and (not p.session or testing)))
        self.meter.setValue(min(100,int(p.session.level/40)) if testing else 0)
        if p.diag.enabled and p.session and not testing and not self.panel.stage=='Result':
            p.diag.update(p,'review' if p.gate else '')
        self.details.setText('FastFlowLM · '+LABELS[a.planner]+'   /   '+VISION[a.vision]+'\n'+
            (p.diag.detail or p.diag.key or 'Ожидание команды' if p.diag.enabled else 'Включите диагностику до нажатия клавиши. Текст останется только в этом окне.'))
        self.copy.setEnabled(bool(p.diag.enabled and p.diag.report))
        if p.warming and self.isVisible() and not self.banner.timer.isActive():
            self.banner.timer.start(50)
        elif not p.warming or not self.isVisible():
            self.banner.timer.stop()

    def reveal(self):
        if self.isVisible() and not ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(int(self.winId()))):
            self.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.sync()

    def hideEvent(self,event):
        if self.panel.session and self.panel.session.mode=='test':
            self.panel.clear('cancel')

    def closeEvent(self,event):
        self.hide()
        event.ignore()
