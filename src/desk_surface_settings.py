"""Russian settings. Changes take effect through the same validated snapshot as the tray."""
from dataclasses import replace
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation, QEasingCurve
from PySide6.QtGui import (QColor, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap)
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDialog, QFrame, QHBoxLayout,
                               QLabel, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
                               QVBoxLayout, QWidget)

from desk_keys import COPILOT, ESC, Probe, label
from desk_preferences import EXECUTABLE, IDLE
from desk_surface import ORANGE, active_area, bubble, font


STYLE = """
QWidget {font:14px 'Segoe UI'; color:#262422}
QDialog, QScrollArea, QFrame#main, QWidget#page {background:#fff; border:0}
QFrame#rail {background:#f7f6f4; border-right:1px solid #eeecea}
QLabel {background:transparent}
QLabel#brand {font:700 22px 'Segoe UI'; color:#1e1d1b}
QLabel#title {font:600 25px 'Segoe UI'; color:#1e1d1b}
QLabel#section {font:600 15px 'Segoe UI'}
QLabel#hint, QLabel#status {font:13px 'Segoe UI'; color:#6b6764}
QLabel#key {font:600 13px 'Segoe UI'; color:#494543; background:#fff;
            border:1px solid #dedbd8; border-bottom:2px solid #dedbd8; border-radius:6px; padding:2px 7px}
QLabel#warning {color:#b43e14; font:600 13px 'Segoe UI'}
QFrame#card {background:#fbfaf9; border:1px solid #ebe8e5; border-radius:14px}
QFrame#line {background:#ebe9e6; border:0}
QPushButton, QComboBox {font:600 14px 'Segoe UI'; color:#302d2b;
                       background:#ffffff; border:1px solid #dfdcda;
                       padding:7px 13px; border-radius:9px}
QPushButton:hover, QComboBox:hover {background:#f6f4f2; border-color:#cdcac7}
QPushButton:pressed {background:#eae7e4}
QPushButton:focus, QComboBox:focus {border:1px solid #e95d27}
QPushButton:disabled, QComboBox:disabled {color:#96918d; background:#f6f5f4}
QPushButton#primary {color:white; background:#262321; border-color:#262321}
QPushButton#primary:hover {background:#484542}
QPushButton#primary:disabled {background:#eeeae6; color:#817c76; border-color:#eeeae6}
QPushButton#accent {background:#fff0e8; color:#b53d11; border:1px solid transparent}
QPushButton#accent:hover {background:#ffe5d7}
QPushButton#accent:focus, QPushButton#primary:focus {border:1px solid #e95d27}
QPushButton#nav {font:600 14px 'Segoe UI'; text-align:left; color:#55514f;
                 background:transparent; border:1px solid transparent; padding:9px 10px}
QPushButton#nav:hover {color:#302d2b; background:#eeece9}
QPushButton#nav:checked {color:#bb3c0d; background:#ffe9db}
QPushButton#nav:focus, QPushButton#nav:checked:focus {border:1px solid #f79b6f}
QFrame#segment {background:#f1efed; border:0; border-radius:11px}
QFrame#segment QPushButton {font:600 14px 'Segoe UI'; padding:7px 5px;
                             color:#69635f; border:1px solid transparent; background:transparent}
QFrame#segment QPushButton:hover {color:#242322; background:#f7f5f3}
QFrame#segment QPushButton:checked {color:#242322; background:#fff; border-color:#e4e0dc}
QFrame#segment QPushButton:focus {border-color:#e95d27}
QComboBox {font:14px 'Segoe UI'; padding-right:29px; selection-color:#242322;
           selection-background-color:#fff0e8}
QComboBox::drop-down {width:24px; border:0}
QComboBox::down-arrow {image:none}
QComboBox QAbstractItemView {background:#fff; color:#222; border:1px solid #e0ddda;
                            outline:0; padding:5px; selection-color:#242322;
                            selection-background-color:#ffe9db}
QScrollBar:vertical {background:#fff; width:8px; margin:4px 0}
QScrollBar::handle:vertical {background:#d6d3d0; border-radius:4px; min-height:20px}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0}
"""

MODES = {
    'tap': ('Нажатие', 'Нажмите один раз, чтобы говорить. Нажмите ещё раз, чтобы выключить микрофон.'),
    'hold': ('Удержание', 'Держите клавишу, пока говорите. При отпускании микрофон выключится.'),
    'both': ('Оба', 'Короткое нажатие включает или выключает микрофон. Можно также удерживать клавишу, пока говорите.'),
}
PAGES = ('Активация', 'Микрофон', 'Оверлей', 'Модели', 'Приложение')
DEVICES = {
    'auto': ('Автоматически', 'Если видеокарта недоступна, Imperio попробует процессор.'),
    'cpu': ('Только процессор', 'Модель работает без видеокарты. При высокой загрузке '
                                'процессора отклик может замедлиться.'),
    'vulkan': ('Видеокарта AMD Radeon', 'Видеокарта может ускорить отклик. Если она недоступна, '
                                       'выберите «Автоматически».'),
}


def glyph(index, active):
    """Draw the same light linework across all five pages at any desktop scale."""
    pixmap = QPixmap(72, 72)
    pixmap.fill(Qt.transparent)
    with QPainter(pixmap) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(3, 3)
        p.setPen(QPen(QColor('#c84515' if active else '#65615d'), 1.75,
                      Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if index == 0:
            p.drawRoundedRect(QRectF(1.5, 5, 21, 14), 3, 3)
            for x in (6, 10, 14, 18):
                for y in (9, 12):
                    p.drawPoint(x, y)
            p.drawLine(8, 15, 16, 15)
        elif index == 1:
            p.drawRoundedRect(QRectF(8.5, 2, 7, 13), 3.5, 3.5)
            p.drawArc(QRectF(5, 4, 14, 14), 180*16, 180*16)
            p.drawLine(12, 18, 12, 22)
            p.drawLine(9, 22, 15, 22)
        elif index == 2:
            p.drawRoundedRect(QRectF(2, 4, 20, 16), 3, 3)
            p.drawRoundedRect(QRectF(7, 13, 10, 3), 1.5, 1.5)
        elif index == 3:
            lines = QPainterPath()
            lines.moveTo(12, 2)
            for x, y in ((22, 7), (12, 12), (2, 7)):
                lines.lineTo(x, y)
            lines.closeSubpath()
            for y in (12, 17):
                lines.moveTo(2, y)
                lines.lineTo(12, y+5)
                lines.lineTo(22, y)
            p.drawPath(lines)
        else:
            for x in (3, 14):
                for y in (3, 14):
                    p.drawRoundedRect(QRectF(x, y, 7, 7), 2, 2)
    return QIcon(pixmap)


def text(value, kind='hint', *, wrap=True):
    widget = QLabel(value, objectName=kind)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(wrap)
    if kind == 'key':
        widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
    return widget


def row(*items, gap=10):
    layout = QHBoxLayout()
    layout.setSpacing(gap)
    for item in items:
        if item is None:
            layout.addStretch()
        elif isinstance(item, QWidget):
            layout.addWidget(item)
        else:
            layout.addLayout(item, 1)
    return layout


def caption(title, subtitle):
    layout = QVBoxLayout()
    layout.setSpacing(3)
    layout.addWidget(text(title, 'section'))
    layout.addWidget(text(subtitle))
    return layout


def line():
    divider = QFrame(objectName='line')
    divider.setFixedHeight(1)
    return divider


def card(parent):
    widget = QFrame(objectName='card')
    parent.addWidget(widget)
    box = QVBoxLayout(widget)
    box.setContentsMargins(17, 15, 17, 15)
    box.setSpacing(12)
    return box


def button(name, handler, kind=''):
    widget = QPushButton(name, objectName=kind)
    widget.setAutoDefault(False)
    widget.setCursor(Qt.PointingHandCursor)
    widget.clicked.connect(handler)
    return widget


class Combo(QComboBox):
    def __init__(self, title):
        super().__init__()
        self.setAccessibleName(title)
        self.setCursor(Qt.PointingHandCursor)

    def wheelEvent(self, event):
        # A wheel gesture over a picker should scroll a short screen.
        event.ignore()

    def paintEvent(self, event):
        super().paintEvent(event)
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor('#6f6965'), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.translate(self.width()-18, self.height()/2)
            p.drawPolyline([QPointF(-4, -2), QPointF(0, 2), QPointF(4, -2)])


class Toggle(QPushButton):
    def __init__(self, title, checked, on_click):
        super().__init__()
        self.setAccessibleName(title)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setAutoDefault(False)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(48, 30)
        self.fraction = float(checked)
        self.transition = QVariantAnimation(self, duration=145, easingCurve=QEasingCurve.OutCubic)
        self.transition.valueChanged.connect(self.progress)
        self.toggled.connect(self.slide)
        self.clicked.connect(on_click)

    def slide(self, checked):
        self.transition.stop()
        self.transition.setStartValue(self.fraction)
        self.transition.setEndValue(float(checked))
        self.transition.start()

    def progress(self, value):
        self.fraction = value
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            if self.hasFocus():
                p.setPen(QPen(QColor(ORANGE), 1))
                p.drawRoundedRect(QRectF(1, 1, 46, 28), 14, 14)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ORANGE if self.isChecked() else '#c6c2bf' if self.isEnabled() else '#e6e3e1'))
            p.drawRoundedRect(QRectF(4, 4, 40, 22), 11, 11)
            p.setBrush(Qt.white)
            p.drawEllipse(QRectF(7 + self.fraction*18, 7, 16, 16))


class Preview(QWidget):
    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.setFixedHeight(185)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            width, height = self.width(), self.height()
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(self.rect()), 14, 14)
            p.setClipPath(clip)
            gradient = QLinearGradient(0, 10, width, height)
            gradient.setColorAt(0, QColor('#ffecd4'))
            gradient.setColorAt(.65, QColor('#ffb881'))
            gradient.setColorAt(1, QColor('#ff7547'))
            p.fillRect(self.rect(), gradient)
            p.setPen(QPen(QColor(255, 255, 255, 120), .9))
            for i in range(24):
                path = QPainterPath()
                path.moveTo(-2, height*.82 + i*3)
                path.cubicTo(width*.24, -120 + 10*i, width*.6, height*1.58,
                             width+2, i*8 - 30)
                p.drawPath(path)
            top = self.panel.prefs.position == 'top'
            sample = 'Покажи следующую страницу'
            w = QFontMetrics(font(15)).horizontalAdvance(sample) + 68
            bubble(p, QRectF((width-w)/2, 0 if top else height-69, w, 48 if top else 42),
                   top, 'listen', sample, .9, .45)


class ShortcutEditor(QDialog):
    def __init__(self, settings, index):
        super().__init__(settings)
        self.index, self.settings, self.probe = index, settings, Probe()
        self.pair = None
        self.setWindowTitle('Клавиша активации')
        self.setFixedWidth(455)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 21, 24, 24)
        layout.setSpacing(14)
        layout.addWidget(text('Нажмите и отпустите сочетание', 'section'))
        self.reading = text('Ожидание…', 'title')
        self.reading.setAlignment(Qt.AlignCenter)
        card(layout).addWidget(self.reading)
        self.help = text('Подойдут F1–F11, F13–F22 и F24, в том числе с Ctrl или Shift. '
                         'Можно использовать Ctrl + Shift с буквой или цифрой.')
        layout.addWidget(self.help)
        layout.addWidget(text('Для Copilot нажмите саму клавишу. Windows и другие приложения '
                              'по-прежнему получат сигнал. Микрофон выключен.'))
        self.save = button('Сохранить', self.accept, 'primary')
        self.save.setEnabled(False)
        layout.addLayout(row(None, button('Отмена', self.reject), self.save))

    def changeEvent(self, event):
        if event.type() == QEvent.ActivationChange and not self.isActiveWindow():
            self.probe = Probe()
        super().changeEvent(event)

    def key(self, code, down):
        if code == ESC and down:
            self.reject()
            return
        result = self.probe.feed(code, down)
        if self.probe.down is not None:
            self.save.setEnabled(False)
            self.reading.setText(label(*self.probe.down))
        if result is None:
            return
        others = [pair for i, pair in enumerate(self.settings.panel.prefs.shortcuts) if i != self.index]
        duplicate = result and (result in others or result[0] == COPILOT and any(
            pair[0] == COPILOT for pair in others))
        self.pair = result if result and not duplicate else None
        self.save.setEnabled(bool(self.pair))
        if not result:
            self.reading.setText('Попробуйте ещё раз')
            self.help.setText('Выберите функциональную клавишу, Copilot или Ctrl + Shift с буквой или цифрой.')
        elif duplicate:
            self.help.setText('Это сочетание уже назначено. Выберите другое.')
        else:
            self.help.setText('Сигнал получен. Нажмите другое сочетание или сохраните это.')


class Settings(QDialog):
    def __init__(self, panel):
        super().__init__()
        self.panel, self.editor = panel, None
        self.setWindowTitle('Настройки Imperio')
        self.setWindowIcon(panel.tray.icon())
        self.setStyleSheet(STYLE)
        area = active_area(panel.native)
        self.resize(min(750, area.width()-36), min(508, area.height()-64))
        self.setMinimumSize(min(650, area.width()-36), min(397, area.height()-64))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        rail = QFrame(objectName='rail')
        rail.setFixedWidth(193)
        layout.addWidget(rail)
        nav = QVBoxLayout(rail)
        nav.setContentsMargins(13, 24, 13, 20)
        nav.setSpacing(4)
        logo = QLabel()
        logo.setPixmap(panel.tray.icon().pixmap(QSize(33, 33), self.devicePixelRatioF()))
        brand = row(logo, text('Imperio', 'brand'), None)
        brand.setContentsMargins(9, 1, 0, 0)
        nav.addLayout(brand)
        nav.addSpacing(25)
        self.navigation = QButtonGroup(self)
        self.stack = QStackedWidget()
        content = QFrame(objectName='main')
        layout.addWidget(content, 1)
        main = QVBoxLayout(content)
        main.setContentsMargins(0, 0, 0, 0)
        main.addWidget(self.stack)
        self.warning = text('', 'warning')
        self.warning.setContentsMargins(30, 0, 28, 16)
        self.warning.hide()
        main.addWidget(self.warning)
        for i, method in enumerate((self.activation, self.microphone, self.overlay, self.models, self.application)):
            link = button('  '+PAGES[i], lambda checked, page=i: self.show_page(page), 'nav')
            link.setCheckable(True)
            link.setIconSize(QSize(20, 20))
            self.navigation.addButton(link, i)
            nav.addWidget(link)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            page = QWidget(objectName='page')
            box = QVBoxLayout(page)
            box.setContentsMargins(30, 25, 30, 24)
            box.setSpacing(15)
            box.addWidget(text(PAGES[i], 'title'))
            box.addSpacing(1)
            method(box)
            box.addStretch()
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        self.state = text('', 'status')
        self.dot = QLabel()
        self.dot.setFixedSize(8, 8)
        nav.addStretch()
        status = row(self.dot, self.state, gap=8)
        status.setContentsMargins(11, 0, 0, 0)
        nav.addLayout(status)
        self.show_page(0)
        self.refresh_models()

    def show_page(self, index):
        self.stack.setCurrentIndex(index)
        for i, item in enumerate(self.navigation.buttons()):
            item.setChecked(i == index)
            item.setIcon(glyph(i, i == index))
        self.navigation.button(index).setFocus()
        if index == 1:
            self.scan(False)

    def change(self, **fields):
        snapshot = replace(self.panel.prefs, **fields)
        ok = self.panel.apply(snapshot)
        self.warning.setText('Не удалось сохранить изменение. Предыдущий выбор сохранён.' if not ok else '')
        self.warning.setVisible(not ok)
        return ok

    def segment(self, field, options):
        container = QFrame(objectName='segment')
        layout = QHBoxLayout(container)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)
        group = QButtonGroup(container)

        def select(value):
            self.change(**{field: value})
            selected = getattr(self.panel.prefs, field)
            group.buttons()[list(options).index(selected)].setChecked(True)
            if field == 'activation':
                self.guide.setText(MODES[selected][1])
            else:
                self.example.update()

        for value, name in options.items():
            item = button(name, lambda checked, v=value: select(v))
            item.setCheckable(True)
            group.addButton(item)
            item.setChecked(getattr(self.panel.prefs, field) == value)
            layout.addWidget(item, 1)
        return container

    def switch(self, title, field):
        def commit(enabled):
            if not self.change(**{field: enabled}):
                control.setChecked(not enabled)
        control = Toggle(title, getattr(self.panel.prefs, field), commit)
        return control

    def activation(self, box):
        box.addWidget(self.segment('activation', {key: info[0] for key, info in MODES.items()}))
        self.guide = text(MODES[self.panel.prefs.activation][1])
        self.guide.setMinimumHeight(37)
        box.addWidget(self.guide)
        shortcuts = card(box)
        self.add = button('+  Добавить', lambda: self.edit(None), 'accent')
        shortcuts.addLayout(row(text('Клавиши активации', 'section'), None, self.add))
        self.items = QVBoxLayout()
        self.items.setSpacing(7)
        shortcuts.addLayout(self.items)
        self.fill()
        shortcuts.addWidget(text('Сочетания остаются доступны другим приложениям.'))
        box.addSpacing(3)
        box.addLayout(row(text('Esc', 'key', wrap=False), text('Остановить управление и выключить микрофон.')))

    def fill(self):
        while self.items.count():
            widget = self.items.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        shortcuts = self.panel.prefs.shortcuts
        for i, pair in enumerate(shortcuts):
            container = QWidget()
            change = button('Изменить', lambda checked, index=i: self.edit(index))
            change.setAccessibleName('Изменить '+label(*pair))
            layout = row(text(label(*pair), 'key', wrap=False), None, change)
            if len(shortcuts) > 1:
                remove = button('Убрать', lambda checked, index=i: self.remove(index))
                remove.setAccessibleName('Убрать '+label(*pair))
                layout.addWidget(remove)
            layout.setContentsMargins(0, 0, 0, 0)
            container.setLayout(layout)
            self.items.addWidget(container)
        self.add.setVisible(len(shortcuts) < 4)

    def remove(self, index):
        shortcuts = list(self.panel.prefs.shortcuts)
        shortcuts.pop(index)
        if self.change(shortcuts=tuple(shortcuts)):
            self.fill()

    def edit(self, index):
        dialog = self.editor = ShortcutEditor(self, index)
        try:
            if dialog.exec() == QDialog.Accepted and dialog.pair:
                shortcuts = list(self.panel.prefs.shortcuts)
                if index is None:
                    shortcuts.append(dialog.pair)
                else:
                    shortcuts[index] = dialog.pair
                if self.change(shortcuts=tuple(shortcuts)):
                    self.fill()
        finally:
            self.editor = None
            dialog.deleteLater()

    def microphone(self, box):
        box.addLayout(row(text('Устройство ввода', 'section'), None,
                          button('Обновить', lambda: self.scan(True))))
        self.mic = Combo('Устройство ввода')
        self.mic.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.mic.activated.connect(self.select_mic)
        self.endpoint = text('')
        box.addWidget(self.mic)
        box.addWidget(self.endpoint)
        box.addSpacing(6)
        info = card(box)
        info.addWidget(text('Когда работает микрофон', 'section'))
        info.addWidget(text('Звук поступает в Imperio только после активации. '
                            'Нажмите Esc, чтобы сразу остановить запись и отменить ожидающие действия.'))
        info.addWidget(line())
        info.addWidget(text('Речь распознаётся на этом компьютере. Imperio не сохраняет аудиозаписи.'))

    def scan(self, refresh):
        self.mic.clear()
        self.mic.addItem('Как в Windows', '')
        try:
            devices = self.panel.inputs(refresh)
        except Exception:
            self.endpoint.setText('Не удалось обновить список. Повторите после завершения записи.')
            self.mic.setEnabled(False)
            return
        self.mic.setEnabled(True)
        names = [name for _, name, _ in devices]
        self.default_device = next((name for _, name, default in devices if default), '')
        for name in dict.fromkeys(names):
            if name and names.count(name) == 1:
                self.mic.addItem(name, name)
        chosen = self.panel.prefs.mic
        if self.mic.findData(chosen) == -1:
            self.mic.addItem('Недоступно · '+chosen, chosen)
        self.unambiguous = {name for name in names if names.count(name) == 1}
        self.select_mic(self.mic.findData(chosen))

    def select_mic(self, index):
        chosen = self.mic.itemData(index)
        if chosen != self.panel.prefs.mic and (not chosen or chosen in self.unambiguous):
            self.change(mic=chosen)
        selected = self.panel.prefs.mic
        self.mic.setCurrentIndex(self.mic.findData(selected))
        if selected and selected not in self.unambiguous:
            self.endpoint.setText('Микрофон недоступен или его имя повторяется. '
                                  'Выберите другой источник или устройство Windows.')
        elif self.default_device or selected:
            self.endpoint.setText(selected or self.default_device)
        else:
            self.endpoint.setText('Нет микрофона по умолчанию. Подключите устройство и обновите список.')

    def overlay(self, box):
        self.example = Preview(self.panel)
        box.addWidget(self.example)
        box.addWidget(self.segment('position', {'capsule': 'Капсула', 'top': 'Верхний край'}))
        box.addWidget(text('Текст появится на экране активного окна и не помешает работе мыши.'))
        box.addLayout(row(button('Показать на экране', self.panel.preview), None))

    def models(self, box):
        status = card(box)
        self.speech = text('', wrap=False)
        self.engine = text('')
        self.model_action = button('', self.panel.toggle_models)
        status.addLayout(row(text('Распознавание речи', 'section'), None, self.speech))
        status.addWidget(line())
        model = QVBoxLayout()
        model.setSpacing(3)
        model.addWidget(text('Понимание и действия', 'section'))
        model.addWidget(self.engine)
        status.addLayout(row(model, self.model_action))
        self.backend = Combo('Ускорение модели понимания')
        for key, (title, _) in DEVICES.items():
            self.backend.addItem(title, key)
        self.backend.activated.connect(self.select_backend)
        self.device_help = text('')
        self.device_help.setMinimumHeight(36)
        device = QVBoxLayout()
        device.setSpacing(5)
        device.addLayout(row(text('Ускорение модели', 'section'), None, self.backend))
        device.addWidget(self.device_help)
        box.addLayout(device)
        box.addWidget(line())
        box.addLayout(row(caption('Подготовка при запуске', 'Для быстрого отклика модель занимает '
                                  'несколько ГБ памяти.'),
                          self.switch('Подготовка при запуске', 'warm')))
        box.addWidget(line())
        self.idle = Combo('Выгружать модель при простое')
        for duration, option in IDLE.items():
            self.idle.addItem(option, duration)
        self.idle.setCurrentIndex(self.idle.findData(self.panel.prefs.standby))
        self.idle.activated.connect(self.set_idle)
        standby = row(text('Выгружать модель при простое', 'section'), self.idle)
        standby.setStretch(0, 1)
        box.addLayout(standby)
        box.addWidget(text('Выгрузка освободит память. Модель загрузится при новом запросе.'))

    def select_backend(self, index):
        value = self.backend.itemData(index)
        if self.backend.isEnabled() and value in DEVICES and value != self.panel.prefs.backend:
            self.change(backend=value)
        self.refresh_models()

    def set_idle(self, index):
        if not self.change(standby=self.idle.itemData(index)):
            self.idle.setCurrentIndex(self.idle.findData(self.panel.prefs.standby))

    def refresh_models(self):
        panel = self.panel
        speech = 'Готово' if panel.enabled else 'Недоступно' if panel.state == 'error' else 'Подготовка'
        self.speech.setText(f'GigaAM v4 · Процессор · {speech}')
        self.engine.setText(panel.detail or 'Gemma 4 E4B · ' + panel.status_name())
        self.backend.setCurrentIndex(self.backend.findData(panel.prefs.backend))
        self.device_help.setText(DEVICES[panel.prefs.backend][1])
        self.backend.setEnabled(not panel.busy and panel.state in ('ready', 'off', 'error'))
        self.model_action.setText(panel.model_action_name())
        self.model_action.setEnabled(panel.model_switchable())
        self.state.setText(panel.status_name())
        color = {'ready':'#349463', 'loading':ORANGE, 'error':'#d13e1d'}.get(panel.state, '#918d87')
        self.dot.setStyleSheet(f'background:{color}; border-radius:4px')

    def application(self, box):
        toggle = self.switch('Запускать при входе в Windows', 'autorun')
        installed = EXECUTABLE.is_file() and self.panel.native
        toggle.setEnabled(installed)
        box.addLayout(row(caption('Запускать при входе в Windows',
                                   'Imperio запустится в системном трее.' if installed else
                                   'Доступно в установленном приложении.'), toggle))
        info = card(box)
        info.addWidget(text('Обработка на компьютере', 'section'))
        info.addWidget(text('Речь и содержимое экрана остаются на устройстве. '
                            'Imperio не сохраняет историю запросов и снимки экрана.'))
        info.addWidget(line())
        info.addWidget(text('Нажмите Esc, чтобы прервать задачу. Уже выполненные действия останутся в силе.'))
        box.addSpacing(4)
        box.addWidget(text('Закрытие настроек оставляет Imperio в трее. '
                           'При выходе модели выгружаются из памяти.'))
        box.addLayout(row(button('Выйти из Imperio', self.panel.quit_app), None))
