"""An inert forecast layout editor. Record local state only inside this fixture."""
from pathlib import Path
import json
import os
from random import Random
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'bench/acceptance')]
from route import FIELDS, FORMATS
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QGroupBox, QHBoxLayout, QLabel,
                               QRadioButton, QVBoxLayout, QWidget)


def chart(path):
    app = QApplication([])
    win = QWidget()
    win.setWindowTitle('Городская метеосводка')
    win.setStyleSheet('font-size:20px; padding:6px;')
    layout = QVBoxLayout(win)
    layout.addWidget(QLabel('Оформление прогноза на неделю'))
    panels = QHBoxLayout()
    layout.addLayout(panels)
    weather = QGroupBox('Показатели')
    formats = QGroupBox('Вид сводки')
    panels.addWidget(weather)
    panels.addWidget(formats)
    left, right = QVBoxLayout(weather), QVBoxLayout(formats)
    checks, radios = {}, {}
    rng = Random(int(sys.argv[3]))

    def record(event, transition=''):
        entry = dict(event=event, transition=transition, t=time.perf_counter_ns(),
                     pid=os.getpid(), hwnd=int(win.winId()), active=win.isActiveWindow(),
                     visible=win.isVisible(), checked=[key for key, w in checks.items() if w.isChecked()],
                     legend=False, route=next((k for k, w in radios.items() if w.isChecked()), ''))
        with path.open('a', encoding='utf8') as file:
            file.write(json.dumps(entry)+'\n')

    def observe(transition):
        record('change', transition)
        QTimer.singleShot(60, lambda: record('settle', transition))

    for key in rng.sample(list(FIELDS), len(FIELDS)):
        item = checks[key] = QCheckBox(FIELDS[key])
        item.setChecked(key == 'rain')
        left.addWidget(item)
        item.toggled.connect(lambda value, key=key: observe(key + ('+' if value else '-')))
    for key in rng.sample(list(FORMATS), len(FORMATS)):
        item = radios[key] = QRadioButton(FORMATS[key])
        item.setChecked(key == 'list')
        right.addWidget(item)
        item.toggled.connect(lambda value, key=key: observe(key) if value else None)
    right.addStretch()
    win.resize(745, 460)
    win.show()
    QTimer.singleShot(90, lambda: record('ready'))
    return app.exec()


if __name__ == '__main__' and sys.argv[1:2] == ['--chart']:
    raise SystemExit(chart(Path(sys.argv[2])))
