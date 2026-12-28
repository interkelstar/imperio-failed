"""Fictional local track library. The process records only its own inert checkbox states."""
from pathlib import Path
import json
import os
import sys
import time
from random import Random
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'bench/acceptance')]
from route import FIELDS
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QVBoxLayout, QWidget


def chart(path):
    app = QApplication([])
    win = QWidget()
    win.setWindowTitle('Библиотека фонотеки')
    box = QVBoxLayout(win)
    box.addWidget(QLabel('Столбцы каталога'))
    win.setStyleSheet('font-size:21px;padding:9px;')
    controls = {}

    def record(event, transition=''):
        entry = dict(event=event, transition=transition, t=time.perf_counter_ns(),
                     pid=os.getpid(), hwnd=int(win.winId()), active=win.isActiveWindow(),
                     visible=win.isVisible(), checked=[key for key, w in controls.items() if w.isChecked()],
                     legend=False, route='')
        with path.open('a', encoding='utf8') as file:
            file.write(json.dumps(entry)+'\n')

    def observe(key, value):
        transition = key + ('+' if value else '-')
        record('change', transition)
        QTimer.singleShot(60, lambda: record('settle', transition))

    for key in Random(int(sys.argv[3])).sample(list(FIELDS), len(FIELDS)):
        item = controls[key] = QCheckBox(FIELDS[key])
        item.setChecked(key == 'duration')
        box.addWidget(item)
        item.toggled.connect(lambda value, key=key: observe(key, value))
    win.resize(620, 480)
    win.show()
    QTimer.singleShot(90, lambda: record('ready'))
    return app.exec()


if __name__ == '__main__' and sys.argv[1:2] == ['--chart']:
    raise SystemExit(chart(Path(sys.argv[2])))
