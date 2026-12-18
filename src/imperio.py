"""Imperio desktop entry point."""
import ctypes as c
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys
import re
import time
from threading import Thread
from PySide6.QtCore import Qt, QObject, QTimer, Signal
from PySide6.QtGui import QCursor, QIcon, QPixmap, QColor, QPainter, QFont
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QVBoxLayout, QSystemTrayIcon, QMenu,QHBoxLayout)
from surface import Home,Ribbon,paint_panel
from audio import Model, Session
from residency import pool
from raw import Input, user
from focus import matches, owner, transition
from commands import parse
import actions

from product import Product
from preferences import F8
from dataclasses import replace

def display_text(text):
    text = re.sub(r'\b(?:пэ дэ эф|пи ди эф|пдф|pdf)\b','PDF',text)
    return re.sub(r'\b(?:блютуз|bluetooth)\b','Bluetooth',text)

class Events(QObject):
    applied=Signal(object,object,str,bool)
    system=Signal(object,str)
    warmed = Signal(bool)
    update = Signal(object,str,str,object)
    ready = Signal(object)
    words = Signal(object,str,bool)
    error = Signal(object,str)
    loaded = Signal(object,str)
    listing = Signal(object,str,object)
    verified = Signal(object,str,bool)

def icon():
    p = QPixmap(64,64)
    p.fill(Qt.transparent)
    brush = QPainter(p)
    brush.setRenderHint(QPainter.Antialiasing)
    brush.setPen(Qt.NoPen)
    brush.setBrush(QColor('#153434'))
    brush.drawRoundedRect(1,1,62,62,19,19)
    brush.setBrush(QColor('#76f2c5'))
    for i,h in enumerate([14,30,44,24,12]):
        brush.drawRoundedRect(10+i*10,32-h//2,5,h,2,2)
    brush.end()
    return QIcon(p)

class Panel(Product,QWidget):
    def __init__(self, app, testing=False):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(492)
        self.warming=self.warm_failed=self.load_failed=False
        self.stage=self.message=''
        self.home=None
        self.setFont(QFont('Segoe UI',11))
        self.setStyleSheet("""
            QLabel {color:#f5f8ff; background:transparent;font-size:18px;font-weight:550}
            QLabel#status {color:#89efd2; font-weight:600; font-size:13px}
            QLabel#detail {color:#b4c3d7; font-size:13px;font-weight:400}
            QPushButton {border:none; border-radius:8px; padding:9px; color:#06231c; background:#83ebc7}
            QPushButton:hover {background:#bef9e5}
        """)
        card = QWidget()
        card.setObjectName('card')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14,11,14,17)
        layout.addWidget(card)
        inner = QVBoxLayout(card)
        inner.setContentsMargins(19,9,19,15)
        inner.setSpacing(5)
        self.status,self.text,self.detail = QLabel(),QLabel(),QLabel()
        self.status.setObjectName('status')
        self.detail.setObjectName('detail')
        header=QHBoxLayout()
        self.wave=Ribbon(self)
        header.addWidget(self.status,1)
        header.addWidget(self.wave)
        inner.addLayout(header)
        self.confirm = QPushButton('Open selected PDF')
        self.confirm.setFocusPolicy(Qt.NoFocus)
        self.confirm.clicked.connect(self.open_pdf)
        for label in (self.status,self.text,self.detail):
            label.setTextFormat(Qt.PlainText)
            label.setWordWrap(True)
            if label is not self.status:
                inner.addWidget(label)
        self.preview_image=QLabel()
        self.preview_image.hide()
        inner.addWidget(self.preview_image)
        inner.addWidget(self.confirm)
        self.testing = testing
        self.model = self.session = self.pending = self.verification = None
        self.context_until = 0
        self.paused = self.held = False
        self.probing = False
        self.probe_key = None
        self.events = Events()
        self.setup_product()
        self.events.system.connect(self.run_system)
        self.events.words.connect(self.words)
        self.events.loaded.connect(self.loaded)
        self.events.error.connect(self.error)
        self.events.listing.connect(self.listing)
        self.events.verified.connect(self.verified)
        self.events.ready.connect(self.ready)
        self.events.update.connect(self.update_agent)
        self.gate=None
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.expire_overlay)
        self.watch = QTimer(self)
        self.watch.setInterval(50)
        self.watch.timeout.connect(self.check)
        self.menu = QMenu()
        self.menu.addAction('Открыть Imperio',self.reveal)
        self.menu.setStyleSheet('QMenu{background:#151d29;color:#eff4ff;padding:7px;border:1px solid #334056;font:14px "Segoe UI"} QMenu::item{padding:9px 22px;border-radius:6px} QMenu::item:selected{background:#284052} QMenu::item:disabled{color:#8095a8}')
        self.menu.addAction('Настройки',lambda:self.home.go(1))
        self.menu.addAction('Диагностика',lambda:self.home.go(2))
        self.menu.addSeparator()
        self.internal=QMenu(self)
        from PySide6.QtGui import QActionGroup
        self.modes=QActionGroup(self.menu)
        for tag,title in [('agent','Агент с проверкой'),('vision','Анализ снимка'),
                          ('locate','Указатель без клика'),('classic','Быстрые команды'),
                          ('live','Ассистент'),('rai','AMD · Gemma'),('qwen-vl','AMD · Qwen3-VL')]:
            item=self.internal.addAction(title)
            item.setData(tag)
            item.setCheckable(True)
            self.modes.addAction(item)
            item.setChecked(tag==('classic' if testing else 'live'))
            item.triggered.connect(self.clear)
        self.menu.addSeparator()
        self.early_review=self.internal.addAction('Навигация')
        self.early_review.setCheckable(True)
        self.early_review.setChecked(True)
        self.early_option = self.internal.addAction('Загрузки')
        self.early_option.setCheckable(True)
        self.early_option.setChecked(True)
        self.free = self.internal.addAction('Только текст')
        self.free.setCheckable(True)
        self.free.toggled.connect(self.clear)
        self.visual=self.internal.addAction('Кадры')
        self.visual.setCheckable(True)
        self.top=self.internal.addAction('Сверху')
        self.top.setCheckable(True)
        self.warm_action=self.menu.addAction('Прогреть ИИ')
        self.warm_action.triggered.connect(self.prime)
        self.events.warmed.connect(self.primed)
        self.menu.addAction('Выгрузить ИИ',self.unload)
        self.pause_action=pause = self.menu.addAction('Пауза')
        pause.setCheckable(True)
        pause.toggled.connect(self.pause)
        self.menu.addAction('Выход',app.quit)
        self.tray = QSystemTrayIcon(icon(),self)
        self.tray.setContextMenu(self.menu)
        app.aboutToQuit.connect(self.unload)
        if not testing:
            self.raw = Input(int(self.winId()),self.key,self.reset_input,lambda:self.device_timer.start(1400))
            app.installNativeEventFilter(self.raw)
            self.home=Home(self)
            self.tray.activated.connect(lambda reason:self.reveal() if reason==QSystemTrayIcon.Trigger else None)
            self.tray.show()
            self.home.show()
            self.load(self.prefs.lang)
            if self.prefs.warm and not self.free.isChecked() and self.modes.checkedAction().data() in ('live','agent','vision'):
                QTimer.singleShot(100,self.prime)

    def nativeEvent(self,kind,message):
        # Keep the source foreground while delivering the mouse press to Qt.
        from ctypes.wintypes import MSG
        if MSG.from_address(int(message)).message==0x21:  # WM_MOUSEACTIVATE
            return True,3  # MA_NOACTIVATE
        return super().nativeEvent(kind,message)

    def paintEvent(self,event):
        paint_panel(self)

    def reveal(self):
        if self.home:
            self.home.reveal()

    def prime(self):
        if self.paused or self.session or self.warming or self.changing:
            return
        self.warming=True
        self.warm_failed=False
        self.warm_action.setEnabled(False)
        if not self.home or not self.home.isVisible():
            self.render('Прогрев ИИ','Микрофон выключен',delay=2500)
        def worker():
            try:
                pool.prime()
                ok=True
            except Exception:
                ok=False
            self.events.warmed.emit(ok)
        Thread(target=worker,daemon=True).start()

    def primed(self,ok):
        self.warming=False
        self.warm_failed=not ok and not self.paused
        self.warm_action.setEnabled(not self.paused)
        if self.home:
            self.home.sync()
        if not self.paused and not self.session and not self.probing and not (self.home and self.home.isVisible()):
            self.render('Локальный ИИ','Готов · '+self.prefs.shortcut if ok and pool.engine else 'Прогрев остановлен',delay=2200)

    def unload(self):
        self.clear()
        pool.release()

    def pause(self,on):
        self.paused = on
        self.pause_action.setText('Продолжить' if on else 'Пауза')
        if not self.bind(replace(self.prefs,reserve=False) if on else self.prefs) and self.home:
            self.home.note('Клавиша занята. Включено обычное наблюдение.')
        self.keyboard.reset()
        self.warm_action.setEnabled(not on)
        self.unload()
        self.tray.setToolTip('Imperio · Пауза' if on else 'Imperio · '+self.prefs.shortcut)

    def load(self,lang):
        self.clear()
        self.model = None
        self.lang = lang
        self.load_failed=False
        if not self.home or not self.home.isVisible():
            self.render('Загрузка '+lang.upper(),'Распознавание речи')
        def worker():
            try:
                m = Model(lang)
            except Exception:
                m = None
            self.events.loaded.emit(m,lang)
        Thread(target=worker,daemon=True).start()

    def loaded(self,m,lang):
        if self.lang != lang:
            return
        self.model = m
        self.load_failed=not bool(m)
        self.tray.setToolTip('Imperio · '+lang.upper()+' · '+self.prefs.shortcut)
        if self.home:
            self.home.sync()
            if self.home.isVisible():
                return
        self.render('Готов  /  '+lang.upper() if m else 'Ошибка распознавания',
                    self.hint() if m else 'Проверьте речевую модель',delay=2500)

    def render(self,status,text,detail='',delay=0):
        self.stage,self.message=status,text
        self.timeout.stop()
        state={'Listening':'Слушаю','Result':'Результат','Starting microphone':'Включаю микрофон',
               'Stopped':'Остановлено','Verifying':'Проверяю','Review / select':'Подтвердите выделение',
               'Review / write':'Подтвердите ввод','Review / tab':'Переключить вкладку?',
               'Review / invoke':'Нажать элемент?', 'Review / toggle':'Изменить флажок?', 'Review / create_tab':'Открыть новую вкладку?', 'Review / system':'Выполнить в Windows?', 'Review / window':'Смена окна','Review / OPEN':'Открыть элемент?',
               'Review / ON':'Включить?','Review / OFF':'Выключить?','Review / SELECT':'Выбрать?',
               'Review / UP':'Прокрутить вверх?','Review / DOWN':'Прокрутить вниз?',
               'Review / scroll':'Подтвердите прокрутку'}.get(status,status)
        if status.startswith('Listening  ·'):
            state='Слушаю  ·  '+status.split('·')[-1].strip()
        if status.startswith('Local AI  /'):
            state='Обрабатываю'
        if status.startswith('Observed change:'):
            state='Действие выполнено'
        if status.startswith('Review  /'):
            state='Проверьте элемент'
        if status.startswith('Early review'):
            state='Подтвердите переход'
        if status=='Correction · review required':
            state='Проверьте уточнение'
        if status=='Transcript only':
            state='Расшифровка'
        if status=='Result':
            text={'No visible change':'Изменения не обнаружены','Window unavailable':'Окно недоступно',
                  'Window did not settle':'Интерфейс продолжает меняться','Action budget reached':'Достигнут лимит действий',
                  'Request changed · check selected tab':'Команда изменилась. Проверьте вкладку.',
                  'Observation stopped':'Наблюдение остановлено','Focus changed':'Смена окна',
                  'Scroll unverified':'Прокрутку не удалось проверить',
                  'Window transition budget reached':'Достигнут лимит переходов',
                  'Stopped · stale':'Окно изменилось','Stopped · unverified':'Изменение не подтверждено',
                  'Stopped · not empty or read only':'Поле занято или доступно только для чтения',
                  'Image unavailable for protected or incomplete window':'Снимок недоступен для этого окна',
                  'Image changed repeatedly':'Изображение меняется. Повторите вопрос.',
                  'Local planning interrupted':'Планирование прервано',
                  'No safe unique target':'Не удалось однозначно определить элемент',
                  'Selection unverified':'Не удалось проверить выбор',
                  'Correction verified':'Исправление принято',
                  'Review expired':'Подтверждение устарело',
                  'Cancelled or ambiguous instruction':'Команда отменена или неоднозначна',
                  'Changed before action':'Окно изменилось. Действие отменено.',
                  'Correction unclear · please repeat':'Повторите уточнение',
                  'No unique control':'Не удалось однозначно определить элемент'}.get(text,text)
            if re.fullmatch(r'Verified \d+ changes',text):
                text='Выполнено действий  ·  '+text.split()[1]
        if status.startswith('Listening') and text:
            text=self.text.fontMetrics().elidedText(text,Qt.ElideLeft,self.width()-69)
            detail=self.hint()
        if getattr(self.session,'direct',False) and status.startswith('Listening'):
            state+=' · Без подтверждений'
        self.status.setText('Imperio   /   '+state)
        self.text.setText((text[:600] if status=='Result' else text[-180:]) or '…')
        if status.startswith('Listening') and self.session and self.session.mode=='live' and self.session.observed:
            detail=self.live_hint()
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))
        self.confirm.setVisible(self.pending is not None or self.gate is not None)
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        rect = screen.availableGeometry()
        if not (status.startswith('Listening') and self.isVisible() and getattr(self,'compact',False)):
            self.adjustSize()
            self.move(rect.center().x()-self.width()//2,rect.top()+22 if self.top.isChecked() else rect.bottom()-self.height()-22)
        self.compact=status.startswith('Listening')
        if not self.isVisible():
            self.show()
            import pywin32_bootstrap,win32gui
            hwnd=int(self.winId())
            flags=win32gui.GetWindowLong(hwnd,-20)
            win32gui.SetWindowLong(hwnd,-20,flags|0x08000000)  # WS_EX_NOACTIVATE
        if delay:
            self.timeout.start(delay)

    def expire_overlay(self):
        reviewing=self.gate is not None
        self.clear('expired')
        if reviewing:
            self.render('Stopped','Подтверждение устарело. Повторите команду.',delay=3000)

    def clear(self,reason=''):
        if self.session and self.session.mode=='test' and self.home:
            self.home.listen.setText('Проверить микрофон')
            if reason!='finished':
                self.home.test_result.setText('Проверка остановлена')
        if reason and self.session and self.stage!='Result':
            self.diag.update(self,reason)
        if self.keyboard.probe and self.keyboard.sample:
            self.ignore_until_up=self.keyboard.sample[0]
        self.keyboard.probe=''
        self.keyboard.sample=None
        self.stage=self.message=''
        if self.session:
            self.session.abort()
        self.gate = None
        self.session = self.pending = self.verification = self.request = None
        self.early = self.probing = False
        self.context_until = 0
        self.timeout.stop()
        self.watch.stop()
        self.hide()
        self.preview_image.hide()
        self.preview_image.clear()
        self.text.clear()
        self.detail.clear()
        self.transcript = self.preview = ''

    def begin(self,fixture=None):
        context = time.monotonic() < self.context_until
        old=self.session
        prior=''
        prior_scope=None
        if (self.prefs.follow and old and old.mode=='live' and not getattr(old,'bridge',None)
                and self.same_focus() and not old.cancel.is_set()):
            prior_scope=getattr(old,'scope',(self.focus,self.focus_pid))
            prior=(old.goal or old.draft)[:400]+' '+str(getattr(old,'completed',[])[-6:])
        self.clear()
        self.context = context
        self.focus = user.GetForegroundWindow()
        self.focus_pid = owner(self.focus)
        mode = self.modes.checkedAction().data()
        if not self.prefs.images and mode in ('vision','locate','rai','qwen-vl') and not self.free.isChecked():
            self.render('Остановлено','Локальные снимки отключены',delay=2500)
            return
        ai = mode!='classic' and not self.free.isChecked()
        self.session = Session(self.events,self.model,fixture,ai or self.free.isChecked())
        self.session.device=self.prefs.mic
        self.session.diagnostic=self.diag.enabled
        if self.diag.enabled:
            self.diag.report=self.diag.detail=''
            self.diag.level=0
            try:
                import psutil
                self.diag.scope=psutil.Process(self.focus_pid).name()
            except Exception:
                self.diag.scope='Активное окно'
        if ai:
            self.session.observe_early=self.prefs.continuous
            self.session.direct=self.prefs.policy=='direct' and mode=='live'
            if self.session.direct and not self.testing:
                key=self.prefs.key
                self.session.physical_hold=lambda:bool(user.GetAsyncKeyState(key)&32768)
            self.session.images_allowed=self.prefs.images
            self.session.task_timeout=self.prefs.timeout
            self.session.vision_backend=self.prefs.vision
            self.session.system_commands=True
            self.session.prior=prior if mode=='live' and prior_scope==(self.focus,self.focus_pid) else ''
            self.session.mode=mode
            self.session.early_review=self.early_review.isChecked()
            self.session.visual_watch=self.visual.isChecked()
        self.intent = self.preview = self.transcript = ''
        self.final = False
        self.stable = 0
        self.request = None
        self.render('Starting microphone','…','Esc для отмены')
        self.watch.start()
        self.session.mark('capture_start')
        self.session.start()
        if ai:
            try:
                from controller import drive
                Thread(target=drive,args=(self.session,self.focus),daemon=True).start()
            except ImportError:
                self.error(self.session,'Run Setup-Agent.ps1 first')

    def update_agent(self,session,status,detail,gate):
        if session is not self.session or session.cancel.is_set():
            return
        if gate and getattr(session,'direct',False):
            self.clear('cancel')
            self.render('Stopped','Не удалось однозначно определить действие',delay=2500)
            return
        if status=='Result' and not session.finished.is_set():
            session.abort()
        self.gate=gate
        if session.marker:
            data,(x,y)=session.marker
            pix=QPixmap()
            pix.loadFromData(data)
            pix=pix.scaled(430,290,Qt.KeepAspectRatio,Qt.SmoothTransformation)
            painter=QPainter(pix)
            from PySide6.QtGui import QPen
            painter.setPen(QPen(QColor('#ef3850'),3))
            painter.drawEllipse(round(x*pix.width()/1000)-10,round(y*pix.height()/1000)-10,20,20)
            painter.end()
            self.preview_image.setPixmap(pix)
            self.preview_image.show()
        if gate and session.check_word and not status.endswith('Image preview'):
            self.confirm.setText('Возможно отрицание · проверьте команду')
        elif gate and hasattr(gate,'clause'):
            self.confirm.setText('Разрешить переход · Esc для отмены')
        elif gate:
            self.confirm.setText('Использовать снимок окна' if status.endswith('Image preview') else 'Подтвердить  ·  Esc для отмены')
        self.render(status,detail or self.transcript,self.transcript if gate else '',
                    15000 if gate or status=='Result' else 0)

        self.diag.update(self,'review' if gate else 'finished' if status=='Result' else '')

    def ready(self,session):
        if self.session is session and session.mode=='test':
            self.home.test_result.setText('Слушаю · команды отключены')
            return
        if self.session is session and not self.final and not self.transcript:
            self.render('Listening  ·  '+self.model.lang.upper(),'…',
                        session.mode or ('Transcript only' if session.free else 'Esc для отмены'))

    def same_focus(self):
        current = user.GetForegroundWindow()
        if self.session and self.session.mode:
            scope=getattr(self.session,'scope',(self.focus,self.focus_pid))
            return matches(*scope,current) or transition(self.session,current)
        if self.focus == current:
            return True
        if self.early and time.monotonic() < self.transition_until:
            name = c.create_unicode_buffer(80)
            user.GetClassNameW(c.c_void_p(current),name,80)
            if name.value == 'CabinetWClass':
                self.focus = current
                self.transition_until = 0
                return True
        return False

    def live_hint(self):
        channel='Интерфейс + кадр' if getattr(self.session,'has_pixels',False) else 'Интерфейс'
        if self.session.stop.is_set():
            return 'Уточняю распознавание…    Esc · Отмена'
        if getattr(self.session,'direct',False):
            return f'Удерживайте {self.prefs.shortcut} для действий    ·    Esc для отмены'
        key=self.prefs.shortcut
        finish=f'Нажмите {key} снова' if self.prefs.toggle else f'Отпустите {key}'
        return f'{finish}, чтобы завершить речь   ·   {channel} {self.session.observed}'

    def check(self):
        if not self.session:
            return
        if not self.same_focus():
            reviewing=self.gate is not None
            self.clear('focus')
            if reviewing:
                self.render('Stopped','Фокус перешёл в другое окно. Команда остановлена.',delay=3000)
        elif self.session.mode=='live' and self.stage.startswith('Listening') and self.session.observed:
            self.detail.setText(self.live_hint())

    def error(self,session,message):
        if session is self.session:
            self.clear('error')
            note='Лимит записи 30 секунд' if 'limit' in message else 'Проверьте микрофон и речевые модели' if 'Audio' in message else 'Локальная модель недоступна'
            if session.mode=='test':
                self.home.test_result.setText(note)
            else:
                self.render('Stopped',note,delay=3200)

    def words(self,session,text,final):
        if session is not self.session or session.cancel.is_set() or self.final:
            return
        if not self.same_focus():
            self.clear('focus')
            return
        self.final = final
        if session.mode=='test':
            self.test_text(session,text,final)
            return
        self.transcript = display_text(text)
        if session.mode and not final:
            if (text if len(text.split())>=2 else '')!=session.draft:
                session.transcript_revision+=1
                session.mark('partial',words=len(text.split()))
            session.draft=text if len(text.split())>=2 else ''
        if getattr(self.gate,'clause',None):
            from agent import navigation_clause
            if navigation_clause(text,self.gate.labels,standalone=True)!=self.gate.clause:
                self.gate=None
                self.confirm.hide()
            elif text:
                if final:
                    session.goal=text
                    session.finished.set()
                self.detail.setText(self.transcript)
                return
        if not final and not text:
            self.detail.setText(self.hint())
            return
        if session.mode:
            if final:
                if not text:
                    self.error(session,'No speech detected')
                    return
                session.goal=text
                session.finished.set()
                self.render('Local AI  /  '+session.mode,text,'Esc для отмены')
            else:
                self.render('Listening',text,self.hint())
            return
        if self.session.free:
            self.render('Transcript only',self.transcript,delay=6000 if final else 0)
            return
        intent = parse(text,self.context)
        text = self.transcript
        if intent != self.intent:
            self.stable = 0
            self.preview = ''
            self.request = None
            self.intent = intent
        self.stable += 1
        if intent in ('downloads','pdf1','pdf2'):
            self.context_until = time.monotonic()+12
        if final:
            if self.early and intent=='downloads':
                self.render('Downloads  /  Modified ↓',text,self.preview,3000)
            elif not intent or (self.early and not intent.startswith('pdf')):
                self.render('No matching command',text or 'No speech detected',delay=2600)
            elif intent.startswith('pdf'):
                self.scan(intent)
            else:
                self.launch(intent)
        elif self.stable == 3 and intent in ('downloads','pdf1','pdf2'):
            self.scan(intent)
            if (not self.early and self.early_option.isChecked() and
                    text.startswith(('открой загрузки','open downloads','otwórz pobrane'))):
                self.early = True
                self.transition_until = time.monotonic()+2
                try:
                    actions.dispatch('downloads')
                except OSError:
                    self.early = False
        elif text and text != self.text.text():
            self.render('Listening',text,self.preview or 'Esc для отмены')

    def scan(self,intent):
        token = self.request = object()
        self.render('Sorting Downloads',self.transcript,'Newest first')
        def worker():
            try:
                rows = actions.files(actions.downloads(),intent.startswith('pdf'))[:3]
            except OSError:
                rows = None
            self.events.listing.emit(token,intent,rows)
        Thread(target=worker,daemon=True).start()

    def listing(self,token,intent,rows):
        if self.session is None or token is not self.request or intent != self.intent:
            return
        if rows is None:
            self.error(self.session,'Downloads unavailable')
            return
        index = 1 if intent=='pdf2' else 0
        self.preview = '\n'.join(('▶  ' if i==index else '    ')+str(i+1)+'   '+row[2].name[:48]
                                 for i,row in enumerate(rows)) or 'No files'
        if self.final and intent.startswith('pdf'):
            if len(rows)<=index:
                self.render('PDF not found',self.transcript,delay=2800)
                return
            self.pending = (index,rows[index])
            self.confirm.setText('Open PDF #'+str(index+1)+'   ·   click to confirm')
            self.render('Загрузки · PDF · '+self.prefs.shortcut,rows[index][2].name,self.preview,12000)
        elif not self.final:
            self.render('Downloads  /  Modified ↓',self.transcript,self.preview)

    def open_pdf(self):
        if self.gate is not None:
            if self.session and self.same_focus():
                if self.session.cancel.is_set() or time.monotonic()>=getattr(self.session,'expires',float('inf')):
                    self.clear('timeout')
                    return
                self.gate.set()
                self.gate=None
                self.render('Verifying',self.transcript)
            else:
                self.clear('focus')
                self.render('Stopped','Окно изменилось. Повторите команду.',delay=3000)
            return
        if not self.pending or not self.session or self.focus != user.GetForegroundWindow():
            self.clear()
            return
        index,row = self.pending
        self.pending = None
        try:
            if actions.files(actions.downloads(),True)[index] != row:
                raise OSError()
            if self.focus != user.GetForegroundWindow():
                raise OSError()
            os.startfile(row[2])
            self.clear()
        except (OSError,IndexError):
            self.error(self.session,'Selection changed or cannot open')

    def run_system(self,session,action):
        if (self.session is session and self.same_focus() and not session.cancel.is_set()
                and time.monotonic()<session.expires):
            session.mark('dispatch',operation='system')
            self.diag.update(self,'finished')
            self.launch(action)

    def launch(self,intent):
        try:
            hwnd = self.focus
            window = intent in actions.WINDOW_ACTIONS
            if window:
                actions.change_window(hwnd,intent)
                path = None
            else:
                path = actions.dispatch(intent)
            self.clear()
            self.render('Запрос передан Windows','Проверьте результат',delay=1600)
            if window or path:
                token = self.verification = object()
                def verify():
                    try:
                        for _ in range(10):
                            time.sleep(.12)
                            if self.verification is not token:
                                return
                            if actions.window_matches(hwnd,intent) if window else actions.folder_visible(path):
                                self.events.verified.emit(token,intent,True)
                                return
                    except Exception:
                        pass
                    self.events.verified.emit(token,intent,False)
                Thread(target=verify,daemon=True).start()
        except OSError:
            self.error(self.session,'Launch failed')

    def verified(self,token,intent,ok):
        if self.verification is token:
            self.render('Проверено' if ok else 'Не удалось проверить','Операция Windows',delay=1400)

if __name__ == '__main__':
    import pywin32_bootstrap
    import win32event,win32api
    signal=win32event.CreateEvent(None,False,False,r'Local\Imperio_Show')
    mutex=win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        win32event.SetEvent(signal)
        sys.exit()
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel = Panel(app)
    def reopen():
        if win32event.WaitForSingleObject(signal,0)==0:
            panel.reveal()
    panel.home.timer.timeout.connect(reopen)
    sys.exit(app.exec())
