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

class Home(QWidget):
    def __init__(self,panel,settings=None):
        super().__init__()
        self.panel=panel
        self.settings=settings or QSettings(str(Path(__file__).resolve().parents[1]/'.local/preferences.ini'),QSettings.IniFormat)
        self.setWindowTitle('Imperio')
        self.setWindowIcon(panel.tray.icon())
        self.setObjectName('shell')
        self.setStyleSheet(CSS)
        self.setMinimumSize(820,606)
        self.resize(894,636)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(self.winId())),20,
                                                   ctypes.byref(ctypes.c_int(1)),4)
        outer=box(self,True,26,18)
        header=box()
        logo=label('')
        logo.setPixmap(panel.tray.icon().pixmap(38,38))
        header.addWidget(logo)
        header.addWidget(label('Imperio','brand'))
        header.addStretch()
        self.pages=QStackedWidget()
        self.group=QButtonGroup(self)
        for i,name in enumerate(('Главная','Настройки','Как пользоваться')):
            b=button(name,lambda _,j=i:self.pages.setCurrentIndex(j),'nav')
            b.setCheckable(True)
            self.group.addButton(b,i)
            header.addWidget(b)
        self.group.button(0).setChecked(True)
        outer.addLayout(header)
        outer.addWidget(self.pages,1)
        main=QWidget()
        self.pages.addWidget(main)
        body=box(main,True,0,16)
        self.banner=Banner()
        body.addWidget(self.banner)
        hero=box(self.banner,True,25,5)
        self.tag=label('●  ЛОКАЛЬНЫЙ РЕЖИМ','accent')
        self.head=label('Запускаем Imperio','headline')
        self.sub=label('Загружаем распознавание речи','muted')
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
        cards=box(None,False,0,16)
        body.addLayout(cards,1)
        inputs,il=card()
        cards.addWidget(inputs,5)
        il.addWidget(label('Управление','title'))
        self.lang=Choice()
        for title,code in [('Русский','ru'),('English','en'),('Polski · beta','pl')]:
            self.lang.addItem(title,code)
        self.mode=Choice()
        names={'agent':'С подтверждением','live':'Live · ассистент','vision':'Вопрос по экрану','locate':'Найти на экране',
               'classic':'Быстрые команды','rai':'Экран · AMD Gemma','qwen-vl':'Экран · AMD Qwen3-VL'}
        for action in panel.modes.actions():
            self.mode.addItem(names[action.data()],action.data())
        row(il,'Язык',self.lang)
        row(il,'Режим',self.mode)
        self.info=label('','muted')
        self.info.setWordWrap(True)
        self.info.setMinimumHeight(40)
        il.addWidget(self.info)
        models,ml=card()
        cards.addWidget(models,4)
        ml.addWidget(label('Состояние системы','title'))
        self.speech=label('','value')
        self.engine=label('','value')
        self.mic=label('','muted')
        row(ml,'Распознавание',self.speech)
        row(ml,'Локальный ИИ',self.engine)
        row(ml,'Микрофон',self.mic)
        self.unload=button('Выгрузить модели ИИ',panel.unload)
        ml.addWidget(self.unload)
        footer=box()
        for key,text in [('F8','Удерживайте, чтобы говорить'),('Esc','Остановить')]:
            footer.addWidget(label(key,'key'))
            footer.addWidget(label(text,'muted'))
            footer.addSpacing(12)
        footer.addStretch()
        footer.addWidget(button('Свернуть в трей',self.hide,'nav'))
        outer.addLayout(footer)
        options,ol=card()
        self.pages.addWidget(options)
        ol.addWidget(label('Настройки','headline'))
        self.startup=Switch()
        self.startup.setChecked(self.settings.value('warm',True,type=bool))
        self.startup.toggled.connect(lambda on:self.settings.setValue('warm',on))
        self.startup.setAccessibleName('Прогревать ИИ при запуске')
        row(ol,'Прогревать ИИ при запуске',self.startup,'Запускает Whisper и Qwen локально, без микрофона.')
        self.switches=[]
        for key,title,note,action in [
            ('early','Навигация во время речи','Live может выбрать вкладку до окончания команды.',panel.early_review),
            ('visual','Отслеживать изображение в Live','Для ответа по экрану Live может сам запросить локальный снимок.',panel.visual),
            ('plain','Только расшифровка','Приостанавливает все действия с интерфейсом.',panel.free),
            ('top','Показывать оверлей сверху','По умолчанию оверлей находится у нижнего края экрана.',panel.top)]:
            control=Switch()
            control.setAccessibleName(title)
            action.setChecked(self.settings.value(key,action.isChecked(),type=bool))
            control.setChecked(action.isChecked())
            control.toggled.connect(action.setChecked)
            action.toggled.connect(control.setChecked)
            action.toggled.connect(lambda val,k=key:self.settings.setValue(k,val))
            row(ol,title,control,note)
            self.switches.append(control)
        self.standby=Choice()
        for text,seconds in [('90 секунд',90),('5 минут',300),('15 минут',900)]:
            self.standby.addItem(text,seconds)
        self.standby.setCurrentIndex(max(0,self.standby.findData(self.settings.value('standby',90,type=int))))
        self.standby.currentIndexChanged.connect(self.change_standby)
        self.change_standby()
        row(ol,'Выгружать ИИ после простоя',self.standby)
        ol.addStretch()
        guide,gl=card()
        self.pages.addWidget(guide)
        gl.addWidget(label('Первая команда','headline'))
        for title,note in [('01    Выберите язык и режим','В режиме Live доступны прокрутка, выбор вкладок и действия с подтверждением.'),
                           ('02    Перейдите в нужное окно','Удерживайте F8 и дождитесь появления волны. Говорите на выбранном языке.'),
                           ('03    Попробуйте «Прокрути вниз»','Отпустите F8. Когда нужно подтверждение, проверьте название элемента и действие.'),
                           ('04    Остановитесь в любой момент','Esc отменяет оставшиеся действия. Новое нажатие F8 заменяет запрос.')]:
            gl.addWidget(label(title,'title'))
            gl.addWidget(label(note,'muted'))
        gl.addWidget(label('Закрытие окна оставляет Imperio в трее. Для выхода выберите Exit в меню значка.','muted'))
        self.mode.setCurrentIndex(max(0,self.mode.findData(self.settings.value('mode','agent'))))
        panel.modes.actions()[self.mode.currentIndex()].setChecked(True)
        self.lang.setCurrentIndex(max(0,self.lang.findData(self.settings.value('lang','ru'))))
        self.lang.activated.connect(lambda _:panel.load(self.lang.currentData()))
        self.mode.activated.connect(lambda i:panel.modes.actions()[i].trigger())
        panel.modes.triggered.connect(lambda _:self.sync())
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.sync)
        self.timer.start(450)
        self.sync()

    def change_standby(self):
        pool.seconds=self.standby.currentData()
        self.settings.setValue('standby',pool.seconds)
        self.panel.warm_action.setText('Warm up AI · '+str(pool.seconds)+' s standby')

    def prepare(self):
        if self.panel.model:
            self.panel.prime()
        else:
            self.panel.load(self.lang.currentData())
        self.sync()

    def sync(self):
        p=self.panel
        current=p.modes.checkedAction().data()
        lang=getattr(p,'lang',self.lang.currentData())
        self.lang.setCurrentIndex(self.lang.findData(lang))
        self.mode.setCurrentIndex(self.mode.findData(current))
        for key,val in [('mode',current),('lang',lang)]:
            if self.settings.value(key)!=val:
                self.settings.setValue(key,val)
        engine=pool.engine
        warm=engine is not None and engine.proc.poll() is None and pool.revision is not None and not p.warming
        listening=bool(p.session and not p.session.done.is_set())
        sdk=current in ('rai','qwen-vl')
        needs_ai=current in ('live','agent','vision') and not p.free.isChecked()
        paused=p.paused
        self.info.setText('Действия отключены. Работает только расшифровка.' if p.free.isChecked() else {
            'live':'Действия и вопросы по экрану. Снимки обрабатываются локально. Проверяйте предложения.',
            'agent':'Проверяйте каждое действие перед выполнением.',
            'classic':'Управление окнами и папкой загрузок.',
            'locate':'Показывает найденную точку без нажатия.',
            'vision':'Вопрос о содержимом активного окна. Снимок обрабатывается локально.'
            }.get(current,'Модель AMD запускается отдельно при каждом запросе.'))
        head,note=('Готов к работе','Перейдите в нужное окно и удерживайте F8')
        if paused:
            head,note='На паузе','Микрофон отключён. Возобновите работу, чтобы продолжить.'
        elif not p.model:
            head,note=('Ошибка запуска','Проверьте установку речевой модели') if p.load_failed else ('Запускаем Imperio','Загружаем распознавание речи')
        elif listening:
            head,note='Слушаю','Отпустите F8, когда закончите говорить'
        elif p.warming:
            head,note='Прогреваем ИИ','Готовим локальные модели речи и управления'
        elif needs_ai and not warm:
            head,note=('Ошибка прогрева','Модель недоступна. Повторите запуск.') if p.warm_failed else ('Голосовой ввод готов','ИИ запустится при первой команде или после прогрева.')
        elif sdk:
            head,note='Голосовой ввод готов','Модель AMD загрузится при первом вопросе.'
        self.head.setText(head)
        self.sub.setText(note)
        self.pause.setText('Продолжить' if paused else 'Пауза')
        self.warm.setText('Повторить запуск' if p.load_failed else 'Подготовка…' if p.warming else 'ИИ прогрет' if warm else 'Прогреть ИИ')
        self.warm.setEnabled(not paused and not p.warming and not p.session and (p.load_failed or bool(p.model and not warm)))
        self.unload.setEnabled(bool(pool.engine or pool.revision) and not p.warming)
        self.speech.setText('Готово' if p.model else 'Ошибка' if p.load_failed else 'Загрузка')
        self.engine.setText('Прогрев' if p.warming else 'Готов' if warm else 'Выгружен')
        self.mic.setText('Слушаю' if listening else 'Выключен')
        if p.warming and self.isVisible() and not self.banner.timer.isActive():
            self.banner.timer.start(50)
        elif not p.warming or not self.isVisible():
            self.banner.timer.stop()

    def reveal(self):
        # A Windows launcher may consume the first ShowWindow with SW_HIDE.
        if self.isVisible() and not ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(int(self.winId()))):
            self.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.sync()

    def closeEvent(self,event):
        self.hide()
        event.ignore()
