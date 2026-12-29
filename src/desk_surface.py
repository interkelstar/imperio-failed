"""Focus-preserving, short-lived speech surface and single-operation confirmation."""
import ctypes
import math
import re
import time

import pywin32_bootstrap
import win32api
import win32gui
from PySide6.QtCore import QRect, QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QFont, QLinearGradient, QPainter,
                           QPainterPath, QPen, QRegion, QTextLayout, QTextOption)
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from desk_keys import ClickGate, LEFT_DOWN, LEFT_UP, user


ORANGE = '#f05b24'
INK = '#242322'
FLAGS = (Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
         Qt.WindowDoesNotAcceptFocus)


def font(size):
    value = QFont('Segoe UI')
    value.setPixelSize(size)
    return value


def active_area(native):
    app = QApplication.instance()
    if native:
        try:
            monitor = win32api.MonitorFromWindow(user.GetForegroundWindow(), 2)
            device = win32api.GetMonitorInfo(monitor)['Device']
            for screen in app.screens():
                if screen.name() == device:
                    return screen.availableGeometry()
        except (win32api.error, TypeError):
            pass
    return app.primaryScreen().availableGeometry()


def no_focus(widget, native):
    widget.setAttribute(Qt.WA_ShowWithoutActivating)
    widget.setAttribute(Qt.WA_TranslucentBackground)
    if native:
        hwnd = int(widget.winId())
        win32gui.SetWindowLong(hwnd, -20, win32gui.GetWindowLong(hwnd, -20) | 0x08000000)


def plain(text):
    # Keep both speech and screen strings as single-line data. Strip
    # directional overrides before rendering potentially untrusted labels.
    return ' '.join(re.sub('[\u200b-\u200f\u202a-\u202e\u2066-\u2069]', '', text).split())


def wrap(text, face, width):
    """Keep long identifiers visible. Qt reports line offsets in UTF-16 units."""
    data = text.encode('utf-16-le', 'surrogatepass')
    layout = QTextLayout(text, face)
    options = QTextOption()
    options.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(options)
    lines = []
    layout.beginLayout()
    while (line := layout.createLine()).isValid():
        line.setLineWidth(width)
        first = 2 * line.textStart()
        part = data[first:first + 2 * line.textLength()]
        lines.append(part.decode('utf-16-le', 'surrogatepass').rstrip())
    layout.endLayout()
    return '\n'.join(lines)


def tile(painter, shape):
    painter.setBrush(Qt.NoBrush)
    for spread, alpha in ((12, 4), (9, 6), (7, 7), (5, 9), (3, 10), (1, 16)):
        painter.setPen(QPen(QColor(48, 32, 21, alpha), spread*2., Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(shape.translated(0., spread * .32))
    painter.fillPath(shape, QColor('#ffffff'))
    painter.setPen(QPen(QColor(64, 34, 20, 22), .8))
    painter.drawPath(shape)


def signal(p, x, y, level, phase, seconds):
    p.setPen(Qt.NoPen)
    if phase in ('listen', 'work'):
        gradient = QLinearGradient(x, y-10, x, y+10)
        gradient.setColorAt(0, QColor('#ff8c35'))
        gradient.setColorAt(1, QColor('#f04419'))
        p.setBrush(gradient)
        for i, base in enumerate((8, 15, 21, 12, 9)):
            wave = .5 + .5 * math.sin(seconds * 12 - i * 1.17)
            h = (4 + 8 * wave if phase == 'work' else
                 4 + (base - 3) * min(1., .28 + level*1.6) * (.54 + .46 * wave))
            p.drawRoundedRect(QRectF(x + (i-2) * 4.65 - 1.45, y - h/2, 2.9, h), 1.45, 1.45)
    else:
        p.setBrush(QColor('#fff0e8'))
        p.drawEllipse(QRectF(x-10.5, y-10.5, 21, 21))
        p.setPen(QPen(QColor('#cb4514'), 2., Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if phase == 'error':
            p.drawLine(x, y-5, x, y+.5)
            p.drawLine(x, y+4, x, y+4.1)
        else:
            check = QPainterPath()
            check.moveTo(x-4.5, y+.1)
            check.lineTo(x-1.6, y+3.1)
            check.lineTo(x+4.5, y-3.1)
            p.drawPath(check)


def bubble(p, rect, top, phase, words, level, seconds):
    x, y, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    cy = rect.center().y() - (1 if top else 0)
    path = QPainterPath()
    if top:
        path.moveTo(x - 15, y)
        path.quadTo(x, y, x, y + 15)
        path.lineTo(x, b - 21)
        path.quadTo(x, b, x + 21, b)
        path.lineTo(r - 21, b)
        path.quadTo(r, b, r, b - 21)
        path.lineTo(r, y + 15)
        path.quadTo(r, y, r + 15, y)
        path.closeSubpath()
    else:
        path.addRoundedRect(rect, 21, 21)
    tile(p, path)
    signal(p, x + 26, cy, level, phase, seconds)
    if not words or rect.width() < 65:
        return
    p.save()
    height = rect.height() - 12
    p.setClipRect(QRectF(x + 43, cy-height/2, rect.width()-55, height))
    p.setPen(QColor(INK))
    p.setFont(font(15))
    p.drawText(QRectF(x + 45, cy-height/2, rect.width()-55, height),
               Qt.AlignLeft | Qt.AlignVCenter, words)
    if phase == 'listen':
        caret = QColor(ORANGE)
        caret.setAlphaF(.63 + .35 * math.cos(seconds * 5.7))
        end = x + 49 + p.fontMetrics().horizontalAdvance(words)
        p.fillRect(QRectF(end, cy - 8, 1.55, 16), caret)
    p.restore()


class Overlay(QWidget):
    """Keep the native bounds fixed throughout an activation, animate the paint only."""
    def __init__(self, native):
        super().__init__(None, FLAGS | Qt.WindowTransparentForInput)
        self.native = native
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setFont(font(15))
        no_focus(self, native)
        self.expire = QTimer(self, singleShot=True)
        self.expire.timeout.connect(self.fade)
        self.animate = QTimer(self, interval=16, timerType=Qt.PreciseTimer)
        self.animate.timeout.connect(self.frame)
        self.phase, self.words, self.previous = 'idle', '', None
        self.fully_painted = False
        self.scope = None
        self.body = QRectF()
        self.extra = 0
        self.level = self.amplitude = self.alpha = self.growth = 0.
        self.closing = False

    def clear(self):
        self.expire.stop()
        self.fully_painted = False
        self.animate.stop()
        self.phase, self.words = 'idle', ''
        self.scope = None
        self.level = self.amplitude = self.alpha = self.growth = 0.
        self.closing = False
        self.hide()

    def fade(self):
        if self.isVisible():
            self.closing = True
            self.last_frame = time.monotonic()
            self.animate.start()

    def present(self, phase, text, level=0., timeout=0, *, scope=None):
        self.expire.stop()
        self.fully_painted = False
        top = self.prefs.position == 'top'
        opening = not self.isVisible() or top != self.top
        detail = phase in ('done', 'error')
        if opening or detail:
            self.area = active_area(self.native)
            self.top = top
            self.limit = min(438, max(100, self.area.width()-124))
        if opening:
            self.alpha = self.growth = 0.
            self.span = 52.
        metrics = self.fontMetrics()
        extra = 0
        if detail:
            self.words = wrap(plain(text), self.font(), self.limit-4)
            bounds = metrics.boundingRect(QRect(), Qt.AlignLeft, self.words)
            width = bounds.width()
            extra = max(0, bounds.height() - metrics.height())
            if width > self.limit or width + 68 > self.area.width() or 92 + extra > self.area.height():
                phase, self.words, scope, extra = 'error', 'Мало места', None, 0
                width = metrics.horizontalAdvance(self.words)
        else:
            self.words = metrics.elidedText(plain(text), Qt.ElideLeft, self.limit)
            width = metrics.horizontalAdvance(self.words)
        if opening or detail or self.extra:
            self.setFixedSize(min(self.area.width(), self.limit+136), 88 + extra)
            self.move(self.area.left() + (self.area.width()-self.width())//2,
                      self.area.top() if top else self.area.bottom() - self.height() - 3)
        self.phase, self.level, self.closing, self.scope = phase, level, False, scope
        self.extra = extra
        self.target_span = 52. if not self.words else width + 68.
        if not self.animate.isActive():
            self.last_frame = time.monotonic()
            self.animate.start()
        self.show()
        self.frame()
        if timeout:
            self.expire.start(timeout)

    def frame(self):
        now = time.monotonic()
        step = min(.08, max(0., now - self.last_frame))
        self.last_frame = now
        self.amplitude += (self.level - self.amplitude) * (1 - math.exp(-17*step))
        ease = 1 - math.exp(-23*step)
        self.span += (self.target_span - self.span) * ease
        self.growth += (self.extra - self.growth) * ease
        self.alpha = max(0., self.alpha-step*8) if self.closing else min(1., self.alpha+step*9)
        if self.closing and self.alpha == 0:
            self.clear()
            return
        if abs(self.target_span - self.span) < .25 and abs(self.extra - self.growth) < .25:
            self.span = self.target_span
            self.growth = self.extra
            if self.phase not in ('work', 'listen') and not self.closing and self.alpha == 1:
                self.animate.stop()
        self.body = QRectF((self.width() - self.span)/2,
                           0. if self.top else 18. + self.extra - self.growth,
                           self.span, (48. if self.top else 42.) + self.growth)
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            if not p.isActive():
                self.fully_painted = False
                return
            p.setCompositionMode(QPainter.CompositionMode_Source)
            p.fillRect(self.rect(), Qt.transparent)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.setRenderHint(QPainter.Antialiasing)
            p.setOpacity(self.alpha)
            p.translate(0., (1-self.alpha)**2 * (-12 if self.top else 8))
            bubble(p, self.body, self.top, self.phase, self.words, self.amplitude, time.monotonic())
        if (self.phase == 'done' and self.alpha == 1. and not self.closing
                and self.span == self.target_span and self.growth == self.extra):
            # A partial invalidation after layout is not evidence that the
            # complete text was painted. Keep a prior full paint of this frame.
            area = self.body.toAlignedRect()
            if self.rect().contains(area) and QRegion(area).subtracted(event.region()).isEmpty():
                self.fully_painted = True
        else:
            self.fully_painted = False


class Confirmation(QWidget):
    """A one-use, non-activating prompt. The host must validate again after approval."""
    def __init__(self, app_name, action, callback, timeout, native, listening, *, interrupt=None):
        super().__init__(None, FLAGS)
        no_focus(self, native)
        self.native = native
        self.callback = callback
        self.until = time.monotonic() + timeout / 1000
        area = active_area(native)
        self.setFixedWidth(max(320, min(432, area.width()-8)))
        self.setWindowTitle('Imperio')
        self.setStyleSheet("""
           QLabel {font: 14px 'Segoe UI'; color: #242322}
           QLabel#origin {font: 600 13px 'Segoe UI'; color: #69635f}
           QLabel#hint {font: 13px 'Segoe UI'; color: #69635f}
           QPushButton {font: 600 14px 'Segoe UI'; background:#f3f2ef;
                        color:#252323; padding: 8px 18px; border:0; border-radius:9px}
           QPushButton:hover {background:#e8e5e2}
           QPushButton#accept {color:white; background:#262321}
           QPushButton#accept:hover {background:#494541}
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(37, 32, 37, 34)
        outer.setSpacing(12)
        origin = QLabel('Imperio   /   ' + plain(app_name), objectName='origin')
        origin.setTextFormat(Qt.PlainText)
        outer.addWidget(origin)
        description = QLabel(plain(action))
        description.setTextFormat(Qt.PlainText)
        outer.addWidget(description)
        indicators = QHBoxLayout()
        self.microphone = QLabel()
        self.listening = None
        self.recording(listening)
        indicators.addWidget(self.microphone)
        indicators.addStretch()
        indicators.addWidget(QLabel('Esc для отмены', objectName='hint'))
        outer.addLayout(indicators)
        buttons = QHBoxLayout()
        buttons.addStretch()
        self.no = QPushButton('Отмена')
        self.yes = QPushButton('Выполнить', objectName='accept')
        for btn in (self.no, self.yes):
            btn.setFocusPolicy(Qt.NoFocus)
            buttons.addWidget(btn)
        def decline():
            # A queued click on a retired card cannot cancel its replacement.
            if self.callback is not None:
                if interrupt is not None:
                    interrupt()
                self.resolve(False)
        self.no.clicked.connect(decline)
        self.yes.clicked.connect(lambda: self.event_part('clicked'))
        outer.addLayout(buttons)
        self.ensurePolished()
        for label in (origin, description):
            label.setAccessibleName(label.text())
            label.setText(wrap(label.text(), label.font(), self.width()-80))
        self.setFixedHeight(outer.sizeHint().height())
        outer.activate()
        self.move(area.left() + (area.width()-self.width())//2, area.bottom() - self.height() - 8)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(lambda: self.resolve(False))
        self.timer.start(timeout)
        self.gate = ClickGate(self.ticks())

    def fits(self):
        self.layout().activate()
        return (active_area(self.native).contains(self.geometry()) and
                all((not self.isVisible() or w.isVisible()) and self.rect().contains(w.geometry()) and
                    w.width() >= w.sizeHint().width() and w.height() >= w.sizeHint().height()
                    for w in self.findChildren(QWidget) if isinstance(w, (QLabel, QPushButton))))

    @staticmethod
    def ticks():
        return ctypes.windll.kernel32.GetTickCount() & 0xffffffff

    def recording(self, active):
        if self.listening != active:
            self.listening = active
            self.microphone.setText('●  Микрофон включён' if active else 'Микрофон выключен')
            color = '#b53d11' if active else '#69635f'
            self.microphone.setStyleSheet(f"font:600 13px 'Segoe UI'; color:{color}")

    def hit(self):
        # Use the position of this message, not a later cursor sample.
        xy = user.GetMessagePos()
        point = ctypes.c_short(xy).value, ctypes.c_short(xy >> 16).value
        hwnd = int(self.winId())
        try:
            top = win32gui.WindowFromPoint(point)
            if not self.isVisible() or (top != hwnd and not win32gui.IsChild(hwnd, top)):
                return None
            x, y = win32gui.ScreenToClient(hwnd, point)
            scale = self.devicePixelRatioF()
            for button in (self.yes, self.no):
                if button.isEnabled() and QRectF(button.geometry()).contains(x/scale, y/scale):
                    return button
        except (win32gui.error, TypeError):
            return None

    def pointer(self, flags, device):
        if flags not in (LEFT_DOWN, LEFT_UP):
            return False
        hit = self.hit()
        if hit is self.no and not self.gate.down:
            return True  # Let the normal cancel button finish its click.
        if hit is not self.yes:
            return False
        self.event_part(flags, device=device, stamp=user.GetMessageTime())
        return True

    def event_part(self, event, **info):
        accepted = self.gate.event(event, self.ticks(), **info)
        if accepted is not None:
            self.resolve(accepted)

    def resolve(self, accepted):
        if self.callback is None:
            return
        self.timer.stop()
        callback, self.callback = self.callback, None
        accepted = accepted and time.monotonic() < self.until and self.isVisible() and self.fits()
        self.hide()
        self.deleteLater()
        callback(bool(accepted))

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            shape = QPainterPath()
            shape.addRoundedRect(QRectF(self.rect()).adjusted(16, 16, -16, -16), 19, 19)
            tile(p, shape)
