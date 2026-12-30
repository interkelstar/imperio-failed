"""Qt-thread product controls. No input device is opened by setup or discovery."""
import time,threading,ctypes
from dataclasses import replace
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from preferences import Prefs,COPILOT,key_name,save
from activation import Keyboard
from health import Diagnostics,sample
from audio import Model,Session
from raw import user
from residency import pool
from focus import owner

class Product:
    def setup_product(self):
        self.prefs=Prefs()
        self.keyboard=Keyboard()
        self.diag=Diagnostics()
        self.changing=False
        self.key_test=''
        self.ignore_until_up=None
        self.device_timer=QTimer(self)
        self.device_timer.setSingleShot(True)
        self.device_timer.timeout.connect(self.refresh_audio)
        self.probe_until=0
        self.events.applied.connect(self.applied)
        self.sentinel=QTimer(self)
        self.sentinel.timeout.connect(self.guard)
        self.sentinel.start(100)

    def bind(self,p):
        if self.testing:
            return True
        return self.keyboard.reserve(int(self.winId()),p)

    def adopt(self,p):
        self.prefs=p
        self.top.setChecked(p.top)
        self.early_review.setChecked(p.early_allowed)
        self.early_option.setChecked(p.early_allowed)
        self.visual.setChecked(p.pixels)
        self.keyboard.reset()
        self.held=False
        self.tray.setToolTip('Imperio 0.1  ·  '+('Пауза' if self.paused else p.shortcut))

    def apply_settings(self,p,test=False):
        if self.changing or self.warming or self.session or self.probing:
            self.home.note('Завершите запрос, проверку или прогрев')
            return
        try:
            p.validate()
            if p.key==COPILOT and self.prefs.key!=COPILOT and not self.keyboard.confirmed:
                raise ValueError('Сначала проверьте нажатие и отпускание Copilot')
            if not self.bind(p if not self.paused else replace(p,reserve=False)):
                raise ValueError('Сочетание занято. Выберите другое или снимите резервирование.')
        except ValueError as exc:
            self.home.note(str(exc))
            return
        old=self.prefs
        self.changing=True
        self.home.note('Проверяем конфигурацию…')
        def check():
            model=None
            try:
                changed=(old.planner,old.context,old.vision,old.final)!=(p.planner,p.context,p.vision,p.final)
                if old.lang!=p.lang or not self.model:
                    model=Model(p.lang)
                pool.configure(p)
                msg='Настройки применены'
                if changed or test:
                    pool.speech()
                    msg=sample(p)
                self.events.applied.emit(p,model,msg,test)
            except Exception:
                self.events.applied.emit(None,None,'Ошибка загрузки. Сохранены прежние настройки.',test)
        threading.Thread(target=check,daemon=True).start()

    def applied(self,p,model,msg,test):
        old=self.prefs
        self.changing=False
        if p and not test:
            try:
                save(self.home.settings,p)
            except Exception:
                msg='Ошибка сохранения. Восстановлены прежние настройки.'
                p=None
        if not p or test:
            if not p or p!=old:
                pool.release()
            pool.configure(old)
            self.bind(old if not self.paused else replace(old,reserve=False))
            if not test:
                self.home.populate(old)
        else:
            if model:
                self.lang=p.lang
                self.model=model
                self.load_failed=False
            self.adopt(p)
            self.home.populate(p)
            self.home.warning.hide()
            self.warm_failed=False
        if self.paused:
            pool.release()
        self.home.note(msg)
        self.home.sync()
        if (not p or test) and old.warm and not pool.engine and not self.paused:
            self.prime()

    def probe(self,kind='check'):
        if self.changing:
            return
        self.clear()
        self.keyboard.reset()
        self.keyboard.probe=kind
        self.probing=True
        self.probe_until=time.monotonic()+15
        self.key_test='Нажмите и отпустите клавишу · 15 с · Esc для выхода'
        if self.home:
            self.home.key_note.setText(self.key_test)
        else:
            self.render('Проверка клавиш',self.key_test)

    def refresh_audio(self):
        if self.session or self.changing:
            self.device_timer.start(1600)
        elif self.home:
            self.home.refresh_inputs(True)

    def guard(self):
        if self.probing and (time.monotonic()>self.probe_until or
                (self.home and not self.home.isActiveWindow())):
            self.clear()
            if self.home:
                self.home.key_note.setText('Проверка завершена. Микрофон не включался.')
        if self.ignore_until_up and not user.GetAsyncKeyState(self.ignore_until_up)&32768:
            self.ignore_until_up=None
        if self.keyboard.held and not self.testing and not user.GetAsyncKeyState(self.prefs.key)&32768:
            self.key(self.prefs.key,False)
        if self.session and self.session.mode and self.session.mode!='test':
            if time.perf_counter()-self.session.started>=self.prefs.timeout:
                self.clear('timeout')
                self.render('Остановлено','Время задачи истекло',delay=2500)

    def reset_input(self):
        self.clear('cancel')
        self.keyboard.reset()
        self.held=False

    def key(self,key,down):
        if key==self.ignore_until_up:
            if not down:
                self.ignore_until_up=None
            return
        k=self.keyboard
        event=k.feed(self.prefs,key,down)
        if event=='cancel':
            self.clear('cancel')
            if self.home:
                self.home.key_note.setText('Отменено')
            return
        if self.probing:
            if event=='down':
                self.probe_time=time.monotonic()
            if event=='invalid':
                self.key_test='Используйте функциональную клавишу или сочетание с модификаторами'
            elif event in ('down','repeat','up'):
                code,mods=k.sample
                duration=int((time.monotonic()-self.probe_time)*1000)
                state={'down':'нажата','repeat':'повтор','up':'отпущена'}[event]
                self.key_test=f'{key_name(code,mods)} · {state} · повторов {k.repeats} · {duration} мс'
                if event=='up':
                    if k.probe=='record' and self.home:
                        self.home.set_key(code,mods)
                    k.sample=None
                    if self.home:
                        k.probe=''
                        self.probing=False
            else:
                return
            if self.home:
                self.home.key_note.setText(self.key_test)
            else:
                self.render('Проверка клавиш',self.key_test)
            return
        if event in ('press','release','repeat'):
            self.held=k.held
            if self.diag.enabled:
                self.diag.key=self.prefs.shortcut+' '+{'press':'↓','release':'↑','repeat':'↻'}[event]
            if self.session and self.session.mode=='test':
                if event=='press':
                    self.session.stop.set()
                return
            if self.home and self.home.isActiveWindow() and self.home.pages.currentIndex()==1 and not self.session:
                return
            if event=='press' and not self.paused and not self.changing and self.model:
                if self.prefs.toggle and self.session and not self.session.stop.is_set():
                    self.session.stop.set()
                else:
                    self.begin()
            elif event=='release' and self.session and not self.prefs.toggle:
                self.session.stop.set()
            return
        if event=='modifier' and down and self.session and not k.held:
            if not self.prefs.mods and self.prefs.key!=COPILOT:
                self.clear('input')
            return
        if event!='other' or not (self.session or self.verification):
            return
        from PySide6.QtGui import QCursor
        if not key:
            if self.session and self.session.mode=='test':
                return
            if (self.pending or self.gate) and self.confirm.rect().contains(self.confirm.mapFromGlobal(QCursor.pos())):
                return
        self.clear('input')

    def test_audio(self,fixture=None):
        if self.session and self.session.mode=='test':
            self.session.stop.set()
            return
        if self.paused or self.changing or not self.model or self.probing:
            return
        self.clear()
        self.focus=user.GetForegroundWindow()
        self.focus_pid=owner(self.focus)
        self.final=False
        s=self.session=Session(self.events,self.model,fixture,True)
        s.mode='test'
        s.device=self.prefs.mic
        s.diagnostic=True
        self.home.test_result.setText('Подключение…')
        self.home.last_partial=''
        self.home.listen.setText('Завершить проверку')
        self.home.sync()
        self.watch.start()
        s.mark('capture_start')
        s.start()

    def test_text(self,s,text,final):
        h=self.home
        if not final:
            if text:
                h.last_partial=text
                h.test_result.setText('Поток   '+text[-105:])
            return
        end=next((x['ms'] for x in s.trace if x['event']=='capture_end'),0)
        ms=max(0,round((time.perf_counter()-s.started)*1000)-end)
        h.test_result.setText('Vosk   '+(s.stream_final or h.last_partial or '—')[-80:]+'\nWhisper   '+
                              (s.beam_final or text or 'Нет речи')[-80:]+f'  ·  {ms} мс после записи')
        self.clear('finished')

    def hint(self):
        key=self.prefs.shortcut
        return (('Нажмите снова ' if self.prefs.toggle else 'Отпустите ')+key+' для завершения    ·    Esc для отмены')
