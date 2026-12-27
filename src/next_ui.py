"""Imperio prototype surface. Only the settings window can take focus."""
import math
import time
from dataclasses import replace

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QMenu, QPushButton, QSystemTrayIcon, QVBoxLayout, QWidget,
)
import pywin32_bootstrap
import win32api
import win32gui

from next_keys import CHORDS, KEYS, Choices, Gestures, label
from raw import Input, user


ORANGE = '#f35c32'
MODES = {
    'tap': ('Нажатие', 'Нажмите один раз, чтобы включить микрофон, и ещё раз, чтобы выключить.'),
    'hold': ('Удержание', 'Удерживайте клавишу, пока говорите. Отпустите, чтобы выключить микрофон.'),
    'both': ('Оба', 'Нажмите коротко, чтобы слушать до следующего нажатия. Или держите клавишу, пока говорите.'),
}


def bars(painter, x, y, level=None):
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(ORANGE))
    for i, h in enumerate((7, 14, 18, 10, 16)):
        if level is not None:
            pulse = 0.5 + 0.5 * math.sin(time.monotonic() * 13 + i * 2)
            h = 4 + (h - 3) * min(1, .1 + level * 2) * (.55 + .45 * pulse)
        painter.drawRoundedRect(QRectF(x + 4.65 * i, y - h / 2, 2.7, h), 1.35, 1.35)


def make_icon():
    pix = QPixmap(96, 96)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(Qt.white)
    p.drawRoundedRect(1, 1, 94, 94, 24, 24)
    p.scale(3.4, 3.4)
    bars(p, 3.5, 14)
    p.end()
    return QIcon(pix)


def active_screen():
    try:
        monitor = win32api.MonitorFromWindow(user.GetForegroundWindow(), 2)
        device = win32api.GetMonitorInfo(monitor)['Device']
        for screen in QApplication.screens():
            if screen.name() == device:
                return screen
    except (win32api.error, TypeError):
        pass
    return QApplication.primaryScreen()


class Panel(QWidget):
    def __init__(self, start, release, cancel, quit_app, focused):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        app = QApplication.instance()
        app.setQuitOnLastWindowClosed(False)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        font = QFont('Segoe UI')
        font.setWeight(QFont.Medium)
        font.setPixelSize(15)
        self.setFont(font)
        self.start, self.release, self.cancel = start, release, cancel
        self.focused = focused
        self.keys = Gestures()
        self.enabled = self.busy = False
        self.settings = None
        self.warning = False
        try:
            self.prefs = Choices.load()
        except (ValueError, KeyError, TypeError, OSError):
            self.prefs = Choices()
            self.warning = True
        self.previous = None
        self.expire = QTimer(self, singleShot=True)
        self.expire.timeout.connect(self.clear)
        self.animate = QTimer(self, interval=40)
        self.animate.timeout.connect(self.update)
        self.watch = QTimer(self, interval=50)
        self.watch.timeout.connect(self.check)
        self.menu = QMenu(self)
        self.menu.addAction('Настройки Imperio', self.configure)
        self.menu.addSeparator()
        self.menu.addAction('Выйти из Imperio', quit_app)
        self.tray = QSystemTrayIcon(make_icon(), self)
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip('Imperio · Запуск')
        self.tray.activated.connect(lambda reason: self.configure() if reason == QSystemTrayIcon.Trigger else None)
        self.tray.show()
        hwnd = int(self.winId())
        win32gui.SetWindowLong(hwnd, -20, win32gui.GetWindowLong(hwnd, -20) | 0x08000000)  # WS_EX_NOACTIVATE
        self.raw = Input(hwnd, self.key, self.interrupt, self.interrupt)
        app.installNativeEventFilter(self.raw)
        self.present('work', 'Запускаю Imperio…')

    def shutdown(self):
        """Disconnect the native callback while the filter and HWND are alive."""
        self.enabled = False
        QApplication.instance().removeNativeEventFilter(self.raw)
        self.watch.stop()
        self.tray.hide()
        self.tray.setContextMenu(None)
        if self.settings is not None:
            self.settings.close()
        self.clear()

    def ready(self):
        self.enabled = True
        shortcut = label(*self.prefs.shortcuts[0])
        self.tray.setToolTip(f'Imperio · {shortcut} · Настройки')
        if self.warning:
            self.present('error', 'Настройки сброшены · ' + shortcut, timeout=5000)
        else:
            prompt = 'Нажмите' if self.prefs.activation == 'tap' else 'Удерживайте'
            self.present('done', f'Imperio готов · {prompt} {shortcut}', timeout=2300)

    def configure(self):
        self.interrupt()
        if not self.settings:
            self.settings = Settings(self)
        self.settings.showNormal()
        self.settings.raise_()
        self.settings.activateWindow()

    def interrupt(self):
        if self.busy or self.keys.listening:
            self.keys.finish()
            self.busy = False
            self.cancel()
            self.clear()

    def key(self, code, down):
        event = self.keys.feed(self.prefs, code, down, user.GetMessageTime(), self.enabled)
        if event == 'cancel':
            self.interrupt()
        elif event == 'release':
            self.release()
            self.present('work', 'Проверяю…')
        elif event == 'start':
            self.previous = None
            if self.busy:
                self.busy = False
                self.cancel()
                self.clear()
            if self.focused() and self.start():
                self.busy = True
                self.present('listen', '')
            else:
                self.keys.finish()
        if (self.keys.held or self.busy) and not self.watch.isActive():
            self.watch.start()

    def check(self):
        # Fail closed on missed release instead of interpreting it as a tap.
        for key in tuple(self.keys.held):
            if not user.GetAsyncKeyState(key) & 0x8000:
                if self.keys.owner and self.keys.owner[0] == key:
                    self.interrupt()
                self.keys.held.discard(key)
        if self.busy and not self.focused():
            self.interrupt()
        if not self.keys.held and not self.busy:
            self.watch.stop()

    def update_status(self, phase, text, level):
        """Receive the current session status on the Qt thread."""
        # Terminal notices are ephemeral even when a poll repeats a status.
        state = (phase, text if phase in ('work', 'listen') else '')
        self.level = level
        if state == self.previous:
            return
        self.previous = state
        self.busy = phase in ('work', 'listen')
        if phase != 'listen':
            self.keys.finish()
        if phase == 'idle':
            if self.phase in ('work', 'listen') and self.enabled:
                self.clear()
        elif phase in ('done', 'error'):
            self.present(phase, text or ('Готово' if phase == 'done' else 'Не удалось'), timeout=2600)
        else:
            self.present(phase, text, level)

    def clear(self):
        self.expire.stop()
        self.animate.stop()
        self.phase = 'idle'
        self.words = ''
        if self.previous and self.previous[0] in ('work', 'listen'):
            self.previous = None
        self.hide()

    def present(self, phase, text, level=0, timeout=0):
        self.expire.stop()
        self.phase, self.level = phase, level
        area = active_screen().availableGeometry()
        metrics = self.fontMetrics()
        tail = text.split()
        limit = min(414, area.width() * 3 // 4)
        words = ' '.join(tail)
        while len(tail) > 1 and metrics.horizontalAdvance(words) > limit:
            tail.pop(0)
            words = '… ' + ' '.join(tail)
        self.words = metrics.elidedText(words, Qt.ElideLeft, limit)
        top = self.prefs.position == 'top'
        w = metrics.horizontalAdvance(self.words) + 69 if self.words else 46
        h = 40 if self.words else 31
        self.body = QRectF(24, 0 if top else 14, w, h + 6 if top else h)
        self.setFixedSize(w + 48, int(self.body.bottom()) + 24)
        self.move(area.center().x() - self.width() // 2, area.top() if top else area.bottom() - h - 33)
        self.show()
        self.update()
        if phase == 'listen':
            self.animate.start()
        else:
            self.animate.stop()
        if timeout:
            self.expire.start(timeout)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.body
        x, y, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
        cy = rect.center().y()
        shape = QPainterPath()
        if self.prefs.position == 'top':
            cy -= 2
            shape.moveTo(x - 14, y)
            shape.quadTo(x, y, x, y + 14)
            shape.lineTo(x, b - 20)
            shape.quadTo(x, b, x + 20, b)
            shape.lineTo(r - 20, b)
            shape.quadTo(r, b, r, b - 20)
            shape.lineTo(r, y + 14)
            shape.quadTo(r, y, r + 14, y)
            shape.closeSubpath()
        else:
            shape.addRoundedRect(rect, 20, 20)
        p.setBrush(Qt.NoBrush)
        for i in range(14, 0, -1):
            p.setPen(QPen(QColor(8, 16, 37, 18 - i), 2 * i, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(shape.translated(0, i * .38))
        p.fillPath(shape, Qt.white)
        if self.phase == 'listen':
            bars(p, x + (14 if self.words else 12), cy, self.level)
            cursor = QColor(ORANGE)
            cursor.setAlphaF(.65 + .35 * math.cos(time.monotonic() * 5.4))
            if self.words:
                p.fillRect(QRectF(r - 20, cy - 8, 1.5, 16), cursor)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ORANGE))
            p.drawEllipse(QRectF(x + 20, cy - 4.5, 9, 9))
        p.setPen(QColor('#151518'))
        p.drawText(QRectF(x + 44, cy - 14, rect.width() - 50, 28), Qt.AlignVCenter, self.words)
        p.end()


STYLE = """
QDialog {background: white}
QWidget {font: 14px "Segoe UI"; color: #191b23}
QLabel#brand {font-size: 24px; font-weight: 700}
QLabel#help {font-size: 13px; color: #5c6272}
QLabel#section {font-weight: 600}
QFrame#card {background: white; border: 1px solid #dfe1e8; border-radius: 14px}
QPushButton, QComboBox {background: #f5f6f9; border: 1px solid #dfe1e8; border-radius: 8px;
                      padding: 6px 12px; font-weight: 550}
QPushButton:hover, QComboBox:hover {background: #eceef3}
QPushButton:focus {border: 1px solid #f35c32}
QPushButton#accent {background: #fff1e9; color: #b83308; border-color: #fff1e9}
QPushButton#accent:hover {background: #ffe4d5}
QPushButton#primary {background: #212126; color: white; border-color: #212126; padding: 7px 22px}
QPushButton#primary:hover {background: #393940}
QFrame#seg {background: #edeef2; border-radius: 10px}
QFrame#seg QPushButton {border-color: transparent; background: transparent; color: #52596a}
QFrame#seg QPushButton:hover {color: #14151a}
QFrame#seg QPushButton:checked {background: white; color: #14151a; border-color: #dfe1e8}
QFrame#seg QPushButton:focus {border-color: #f35c32}
"""


class Settings(QDialog):
    """A small, tray-only editor. The panel still owns the single Raw Input sink."""
    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.setWindowIcon(panel.tray.icon())
        self.setWindowTitle('Настройки Imperio')
        self.setStyleSheet(STYLE)
        self.setFixedWidth(590)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(16)
        head = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(panel.tray.icon().pixmap(38, 38))
        head.addWidget(icon)
        head.addWidget(QLabel('Imperio', objectName='brand'))
        head.addStretch()
        head.addWidget(QLabel('Настройки', objectName='help'))
        layout.addLayout(head)
        card = QFrame(objectName='card')
        layout.addWidget(card)
        box = QVBoxLayout(card)
        box.setContentsMargins(18, 14, 18, 17)
        box.setSpacing(10)
        row = QHBoxLayout()
        row.addWidget(QLabel('Клавиши запуска', objectName='section'))
        row.addStretch()
        self.add = QPushButton('+  Добавить', objectName='accent')
        self.add.clicked.connect(lambda: self.edit())
        row.addWidget(self.add)
        box.addLayout(row)
        self.keys = QGridLayout()
        box.addLayout(self.keys)
        self.fill()
        self.help = QLabel(MODES[panel.prefs.activation][1], objectName='help', wordWrap=True)
        box.addLayout(self.segment('Активация', 'activation', {k: v[0] for k, v in MODES.items()}))
        box.addWidget(self.help)
        layout.addLayout(self.segment('Положение оверлея', 'position',
                                      {'capsule': 'Капсула', 'top': 'Верхний край'}))
        self.note = QLabel(objectName='help', wordWrap=True)
        layout.addWidget(self.note)
        footer = QHBoxLayout()
        footer.addWidget(QLabel('Esc   Остановить и выключить микрофон', objectName='help'))
        footer.addStretch()
        close = QPushButton('Готово', objectName='primary')
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        layout.addLayout(footer)
        self.notice()

    def notice(self, error=''):
        self.note.setText(error or 'Команды работают только в окне для пробы. Сочетания остаются доступны браузеру.')

    def segment(self, title, field, options):
        row = QHBoxLayout()
        row.addWidget(QLabel(title, objectName='section'))
        row.addStretch()
        card = QFrame(objectName='seg')
        row.addWidget(card)
        inner = QHBoxLayout(card)
        inner.setContentsMargins(3, 3, 3, 3)
        inner.setSpacing(1)
        group = QButtonGroup(card)
        for value, name in options.items():
            btn = QPushButton(name, checkable=True)
            group.addButton(btn)
            btn.setChecked(value == getattr(self.panel.prefs, field))
            inner.addWidget(btn)
            btn.clicked.connect(lambda _, v=value: self.select(field, v, group, options))
        return row

    def select(self, field, value, group, options):
        if not self.commit(replace(self.panel.prefs, **{field: value})):
            group.buttons()[list(options).index(getattr(self.panel.prefs, field))].setChecked(True)
        elif field == 'activation':
            self.help.setText(MODES[value][1])
        else:
            self.panel.present('done', 'Предпросмотр', timeout=1500)

    def commit(self, prefs):
        try:
            prefs.save()
        except OSError:
            self.notice('Не удалось сохранить настройки.')
            return False
        self.panel.prefs = prefs
        self.panel.tray.setToolTip(f'Imperio · {label(*prefs.shortcuts[0])} · Настройки')
        self.notice()
        return True

    def fill(self):
        while self.keys.count():
            self.keys.takeAt(0).widget().deleteLater()
        shortcuts = self.panel.prefs.shortcuts
        for i, shortcut in enumerate(shortcuts):
            btn = QPushButton(label(*shortcut))
            btn.setToolTip('Изменить сочетание')
            btn.clicked.connect(lambda _, index=i: self.edit(index))
            self.keys.addWidget(btn, i // 2, i % 2, Qt.AlignLeft)
        self.add.setVisible(len(shortcuts) < 4)

    def edit(self, index=None):
        items = list(self.panel.prefs.shortcuts)
        dialog = QDialog(self)
        dialog.setWindowTitle('Клавиша запуска')
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        combo = QComboBox()
        available = [(k, m) for m in CHORDS for k in KEYS
                     if (k, m) not in items or (index is not None and (k, m) == items[index])]
        combo.addItems([label(*item) for item in available])
        if index is not None:
            combo.setCurrentIndex(available.index(items[index]))
        layout.addWidget(combo)
        row = QHBoxLayout()
        if index is not None and len(items) > 1:
            remove = QPushButton('Удалить', objectName='accent')
            remove.clicked.connect(lambda: dialog.done(2))
            row.addWidget(remove)
        back = QPushButton('Отмена')
        back.clicked.connect(dialog.reject)
        row.addWidget(back)
        save = QPushButton('Сохранить', objectName='primary')
        save.clicked.connect(dialog.accept)
        row.addWidget(save)
        layout.addLayout(row)
        result = dialog.exec()
        if result == 2:
            items.pop(index)
        elif result == QDialog.Accepted:
            chosen = available[combo.currentIndex()]
            if index is None:
                items.append(chosen)
            else:
                items[index] = chosen
        else:
            return
        if self.commit(replace(self.panel.prefs, shortcuts=tuple(items))):
            self.fill()
