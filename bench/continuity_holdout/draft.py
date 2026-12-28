"""Inert Qt page preview with no printing, file actions or network access."""
import json
import os
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns

from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QApplication, QCheckBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

MARKS = {'rulers': 'Линейки', 'fold': 'Линии сгиба', 'grid': 'Координатная сетка',
         'margin': 'Поля страницы', 'number': 'Нумерация листов', 'guides': 'Направляющие',
         'border': 'Границы печати', 'crop': 'Метки обрезки'}
DEFAULT = ('guides', 'border')


class Proof(QWidget):
    drawn = None

    def paintEvent(self, event):
        state = self.parentWidget().selected()
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor('#e0e9ee'))
        painter.setWindow(0, 0, 280, 350)
        painter.fillRect(25, 16, 230, 318, QColor('#ffffff'))
        painter.fillRect(56, 83, 169, 96, QColor('#e2eedf'))
        painter.fillRect(56, 54, 114, 13, QColor('#495f71'))
        for y in range(197, 264, 14):
            painter.fillRect(56, y, 150, 6, QColor('#b4c5d0'))
        if 'grid' in state:
            painter.setPen(QColor('#c9c4c6'))
            for x in range(32, 250, 12):
                painter.drawLine(x, 20, x, 330)
            for y in range(24, 330, 12):
                painter.drawLine(28, y, 252, y)
        if 'guides' in state:
            painter.setPen(QColor('#6f56dd'))
            painter.drawLine(89, 0, 89, 350)
            painter.drawLine(0, 72, 280, 72)
        if 'border' in state:
            painter.setPen(QColor('#e9963f'))
            painter.drawRect(34, 24, 212, 302)
        if 'margin' in state:
            painter.setPen(QColor('#527c5c'))
            painter.drawRect(47, 42, 186, 267)
        if 'fold' in state:
            painter.setPen(QPen(QColor('#b33b58'), 2))
            for x in range(26, 252, 8):
                painter.drawLine(x, 174, x+4, 174)
        if 'rulers' in state:
            painter.setPen(QColor('#233046'))
            for x in range(27, 253, 7):
                painter.drawLine(x, 4, x, 11)
        if 'crop' in state:
            painter.setPen(QColor('#233046'))
            for y in (16, 334):
                painter.drawLine(9, y, 22, y)
                painter.drawLine(258, y, 271, y)
        if 'number' in state:
            painter.setPen(QColor('#233046'))
            painter.drawText(138, 299, '7')
        painter.end()
        self.drawn = state


class Layout(QWidget):
    def selected(self):
        return sorted(k for k, control in self.controls.items() if control.isChecked())

    def __init__(self, path, seed):
        super().__init__()
        self.path = path
        self.setWindowTitle('Лист · Учебный макет')
        self.setStyleSheet("QWidget {font:16px 'Segoe UI'; background:#f6fafb; color:#224156}"
                           "QLabel {font:600 21px 'Segoe UI'} QCheckBox {padding:4px}")
        frame = QHBoxLayout(self)
        frame.setContentsMargins(22, 18, 22, 18)
        frame.setSpacing(22)
        self.panel = Proof(self)
        self.panel.setAccessibleName('Макет')
        frame.addWidget(self.panel, 4)
        options = QVBoxLayout()
        options.addWidget(QLabel('Разметка листа'))
        self.order = Random(seed).sample(list(MARKS), len(MARKS))
        self.controls = {}
        for key in self.order:
            control = self.controls[key] = QCheckBox(MARKS[key])
            control.setChecked(key in DEFAULT)
            control.toggled.connect(lambda value, name=key: self.changed(name + ('+' if value else '-')))
            options.addWidget(control)
        options.addStretch()
        frame.addLayout(options, 3)
        self.resize(615, 437)
        self.controls['crop'].setFocus()

    def changed(self, transition):
        self.emit_state('change', transition)
        QTimer.singleShot(0, lambda: self.settle(transition))

    def settle(self, transition):
        self.panel.repaint()
        self.emit_state('settle' if transition is not None else 'ready', transition)

    def emit_state(self, event, transition):
        row = dict(t=perf_counter_ns(), event=event, transition=transition,
                   checked=self.selected(), drawn=self.panel.drawn, route='preview', legend=False,
                   visible=self.isVisible() and self.panel.isVisible(), active=self.isActiveWindow(),
                   order=self.order)
        if event == 'ready':
            row.update(hwnd=int(self.winId()), pid=os.getpid())
        with self.path.open('a', encoding='utf8') as file:
            file.write(json.dumps(row) + '\n')


if __name__ == '__main__':
    app = QApplication([])
    window = Layout(Path(sys.argv[1]), int(sys.argv[2]))
    window.show()
    window.raise_()
    window.activateWindow()
    QTimer.singleShot(260, lambda: window.settle(None))
    QTimer.singleShot(120000, app.quit)
    sys.exit(app.exec())
