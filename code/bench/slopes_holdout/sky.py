"""An inert mineral collection. Record local state only inside this fixture."""
from pathlib import Path
import json
import os
from random import Random
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'bench/acceptance')]
from route import FIELDS, FORMATS, DESKS
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QGroupBox, QHBoxLayout, QLabel,
                               QRadioButton, QVBoxLayout, QWidget)


def chart(path):
    app = QApplication([])
    win = QWidget()
    win.setWindowTitle('Экспонаты')
    win.setStyleSheet('font-size:20px; padding:5px; color:#151f28; background:#edf2f8;')
    layout = QVBoxLayout(win)
    layout.addWidget(QLabel('Коллекция камней'))
    panels = QHBoxLayout()
    layout.addLayout(panels)
    elements = QGroupBox('Описание образца')
    formats = QGroupBox('Вид')
    panels.addWidget(formats)
    panels.addWidget(elements)
    left, right = QVBoxLayout(elements), QVBoxLayout(formats)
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
        item.setChecked(key == 'name')
        left.addWidget(item)
        item.toggled.connect(lambda value, key=key: observe(key + ('+' if value else '-')))
    for key in rng.sample(list(FORMATS), len(FORMATS)):
        item = radios[key] = QRadioButton(FORMATS[key])
        item.setChecked(key == 'cards')
        right.addWidget(item)
        item.toggled.connect(lambda value, key=key: observe(key) if value else None)
    right.addStretch()
    win.resize(745, 460)
    win.show()
    QTimer.singleShot(90, lambda: record('ready'))
    return app.exec()


if __name__ == '__main__' and sys.argv[1:2] == ['--chart']:
    raise SystemExit(chart(Path(sys.argv[2])))


def display(path, key):
    # Two distinct top-level processes. Only passive labels, no editor,
    # links, settings or handlers for commands from the tested application.
    app = QApplication([])
    win = QWidget()
    win.setWindowTitle(DESKS[key])
    layout = QVBoxLayout(win)
    layout.addWidget(QLabel(DESKS[key]))
    layout.addWidget(QLabel({'caves': 'Большой грот и подземное озеро', 'quarry': 'Западный и южный склоны'}[key]))
    win.setStyleSheet('font-size:23px; padding:12px;')
    win.resize(550, 265)
    win.move(80 if key == 'quarry' else 370, 140 if key == 'quarry' else 215)

    # Log the fixture's own activation edges, independent of the host and
    # without enumerating, identifying or logging any foreign foreground.
    import ctypes
    foreground = ctypes.windll.user32.GetForegroundWindow
    foreground.restype = ctypes.c_void_p
    last = None

    def report(event='state'):
        nonlocal last
        handle = int(win.winId())
        active = foreground() == handle
        if event != 'ready' and last == active:
            return
        last = active
        with path.open('a', encoding='utf8') as file:
            file.write(json.dumps(dict(event=event, key=key, t=time.perf_counter_ns(),
                                       pid=os.getpid(), hwnd=handle,
                                       active=active, visible=win.isVisible()))+'\n')

    win.show()
    poll = QTimer(win)
    poll.timeout.connect(report)
    poll.start(12)
    QTimer.singleShot(100, lambda: report('ready'))
    return app.exec()


if __name__ == '__main__' and sys.argv[1:2] == ['--display']:
    raise SystemExit(display(Path(sys.argv[2]), sys.argv[3]))
