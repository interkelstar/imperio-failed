"""Disposable local movie shortlist. No external data, action or storage."""
import json
import os
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel,
                               QListWidget, QVBoxLayout, QWidget)

FILTERS = {
    'subs': 'С субтитрами', 'family': 'Семейные сеансы', 'local': 'В моём районе',
    'seats': 'Мягкие кресла', 'outside': 'Под открытым небом', 'evening': 'Вечерние показы',
    'original': 'Оригинальная озвучка', 'early': 'Утренние показы',
}
MOVIES = {
    'winter': 'Зимний сад · 109 мин',
    'island': 'Остров маяков · 117 мин',
    'lake': 'Озеро в тумане · 92 мин',
    'orbit': 'Большая орбита · 132 мин',
    'river': 'Вдоль реки · 68 мин',
}


class Filter(QCheckBox):
    drawn = None

    def paintEvent(self, event):
        super().paintEvent(event)
        self.drawn = self.isChecked()


class Movies(QListWidget):
    drawn = None

    def paintEvent(self, event):
        super().paintEvent(event)
        self.drawn = self.currentRow()


class Repertoire(QWidget):
    def __init__(self, path, seed, selected):
        super().__init__()
        self.path = path
        self.setWindowTitle('Кадр · Моя афиша')
        self.setStyleSheet("""
            QWidget {font:15px 'Segoe UI'; color:#292633; background:#fffefb;}
            QLabel#heading {font:600 24px 'Segoe UI'; color:#633b6e;}
            QLabel#caption {font:600 14px 'Segoe UI'; color:#716a7e;}
            QCheckBox {padding:2px 6px;}
            QListWidget {border:1px solid #e8dcee; padding:6px; border-radius:5px;}
            QListWidget::item {height:42px; padding-left:8px;}
            QListWidget::item:selected {color:#553159; background:#f0dcfb;}
            QFrame#rule {background:#ecdfef;}
        """)
        box = QVBoxLayout(self)
        box.setContentsMargins(24, 18, 24, 18)
        box.setSpacing(12)
        box.addWidget(QLabel('Моя афиша', objectName='heading'))
        panels = QHBoxLayout()
        panels.setSpacing(20)
        box.addLayout(panels)
        left, right = QVBoxLayout(), QVBoxLayout()
        panels.addLayout(left, 4)
        rule = QFrame(objectName='rule')
        rule.setFixedWidth(1)
        panels.addWidget(rule)
        panels.addLayout(right, 6)
        left.addWidget(QLabel('Условия подбора', objectName='caption'))
        right.addWidget(QLabel('Сохранённые фильмы', objectName='caption'))
        rng = Random(seed)
        self.order = rng.sample(list(FILTERS), len(FILTERS))
        self.routes = rng.sample(list(MOVIES), len(MOVIES))
        self.checks = {}
        for key in self.order:
            control = self.checks[key] = Filter(FILTERS[key])
            control.setChecked(key in selected)
            control.toggled.connect(lambda value, name=key: self.changed(name + ('+' if value else '-')))
            left.addWidget(control)
        left.addStretch()
        self.movies = Movies()
        self.movies.addItems([MOVIES[key] for key in self.routes])
        self.movies.setCurrentRow(self.routes.index('winter'))
        self.movies.currentRowChanged.connect(
            lambda row: self.changed(self.routes[row] if row >= 0 else 'clear'))
        right.addWidget(self.movies, 1)
        self.total = QLabel()
        right.addWidget(self.total)
        self.update_total()
        self.resize(690, 427)
        self.checks['local'].setFocus()

    def update_total(self):
        self.total.setText('Выбрано условий   ' + str(sum(c.isChecked() for c in self.checks.values())))

    def changed(self, transition):
        self.update_total()
        self.emit_state('change', transition)
        QTimer.singleShot(0, lambda: self.settle(transition))

    def settle(self, transition):
        # Record the controls' actual painted state after signal dispatch.
        for control in self.checks.values():
            control.repaint()
        self.movies.viewport().repaint()
        self.emit_state('settle' if transition is not None else 'ready', transition)

    def emit_state(self, event, transition):
        current = self.movies.currentRow()
        drawn = self.movies.drawn
        painted = (drawn == current and all(c.drawn == c.isChecked() and c.isVisible()
                                          for c in self.checks.values())
                   and self.movies.isVisible() and current >= 0
                   and self.movies.viewport().rect().contains(
                       self.movies.visualItemRect(self.movies.item(current))))
        row = dict(t=perf_counter_ns(), event=event, transition=transition,
                   checked=sorted(k for k, item in self.checks.items() if item.isChecked()),
                   route=self.routes[current] if current >= 0 else None,
                   legend=False, visible=self.isVisible(), active=self.isActiveWindow(),
                   focus=next((k for k, item in self.checks.items() if item.hasFocus()), None),
                   painted=painted, order=self.order, routes=self.routes)
        if event == 'ready':
            row.update(hwnd=int(self.winId()), pid=os.getpid())
        with self.path.open('a', encoding='utf8') as file:
            file.write(json.dumps(row) + '\n')


if __name__ == '__main__':
    app = QApplication([])
    window = Repertoire(Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(','))
    window.show()
    window.raise_()
    window.activateWindow()
    QTimer.singleShot(260, lambda: window.settle(None))
    QTimer.singleShot(120000, app.quit)
    sys.exit(app.exec())
