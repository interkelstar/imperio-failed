"""A disposable Qt application with an observer independent of Imperio."""
import json
import os
from pathlib import Path
import random
import sys
from time import perf_counter_ns

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QGridLayout,
                               QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget)

LAYERS = {
    'water':'Источники питьевой воды', 'lunch':'Зоны для пикника', 'cover':'Укрытия от дождя',
    'boats':'Причалы', 'swim':'Места для купания', 'north':'Северная парковка',
    'south':'Южная парковка', 'wifi':'Стоянки с Wi-Fi'
}
PATHS = {'short':'Зелёный мыс · 2 км', 'medium':'Можжевеловый лес · 7 км',
         'long':'Старый карьер · 11 км'}


class Trail(QWidget):
    def __init__(self, seed, journal):
        super().__init__()
        self.journal = journal
        self.rng = random.Random(seed)
        self.setWindowTitle('Тропа · Конструктор карты')
        self.setStyleSheet("QWidget {font:16px 'Segoe UI'; color:#132e36; background:#fffef9}"
                           "QLabel#title {font:600 24px 'Segoe UI'; color:#25483b}"
                           "QPushButton {padding:8px; background:#e2eee7; border-radius:7px}"
                           "QListWidget {border:1px solid #c0c6c5; padding:4px}"
                           "QListWidget::item {height:29px} QListWidget::item:selected {background:#cae3d6}"
                           "QCheckBox {padding:3px}")
        frame = QVBoxLayout(self)
        frame.setContentsMargins(26, 22, 26, 22)
        frame.setSpacing(14)
        frame.addWidget(QLabel('Тропа', objectName='title'))
        frame.addWidget(QLabel('Слои карты'))
        layers = QGridLayout()
        self.order = list(LAYERS)
        self.rng.shuffle(self.order)
        self.checks = {}
        for i, key in enumerate(self.order):
            entry = self.checks[key] = QCheckBox(LAYERS[key])
            layers.addWidget(entry, i//2, i%2)
            entry.toggled.connect(lambda checked, k=key: self.changed(k+('+' if checked else '-')))
        frame.addLayout(layers)
        frame.addWidget(QLabel('Маршруты'))
        self.items = QListWidget()
        self.routes = list(PATHS)
        self.rng.shuffle(self.routes)
        self.items.addItems([PATHS[k] for k in self.routes])
        self.items.setFixedHeight(105)
        self.items.currentRowChanged.connect(lambda i: self.changed(self.routes[i] if i >= 0 else 'clear'))
        frame.addWidget(self.items)
        self.legend = QPushButton('Показать условные знаки')
        self.legend.setCheckable(True)
        self.legend.toggled.connect(self.symbols)
        frame.addWidget(self.legend)
        self.hint = QLabel()
        self.hint.setFixedHeight(24)
        frame.addWidget(self.hint)
        self.resize(595, 525)
        self.checks[self.order[0]].setFocus()

    def symbols(self, enabled):
        self.hint.setText('Пунктир — пешеходная тропа. Круг — место отдыха.' if enabled else '')
        self.legend.setText('Скрыть условные знаки' if enabled else 'Показать условные знаки')
        self.changed('legend+' if enabled else 'legend-')

    def changed(self, transition):
        self.emit_state('change', transition)
        QTimer.singleShot(18, lambda: self.emit_state('settle', transition))

    def emit_state(self, event, transition=None):
        item = self.items.currentRow()
        row = dict(t=perf_counter_ns(), event=event, transition=transition,
                   checked=[k for k, item in self.checks.items() if item.isChecked()],
                   route=self.routes[item] if item >= 0 else None, visible=self.isVisible(),
                   legend=self.legend.isChecked(), active=self.isActiveWindow())
        if event == 'ready':
            row.update(hwnd=int(self.winId()), pid=os.getpid(), order=self.order, routes=self.routes)
        with self.journal.open('a', encoding='utf8') as file:
            file.write(json.dumps(row)+'\n')


if __name__ == '__main__':
    app = QApplication([])
    window = Trail(int(sys.argv[1]), Path(sys.argv[2]))
    window.show()
    window.raise_()
    window.activateWindow()
    QTimer.singleShot(220, lambda: window.emit_state('ready'))
    QTimer.singleShot(120000, app.quit)
    sys.exit(app.exec())
