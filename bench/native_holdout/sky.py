"""An inert desktop chart with its own append-only event record."""
from pathlib import Path
import json
import os
import sys
import time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QVBoxLayout, QWidget


def chart(path):
    app = QApplication([])
    win = QWidget()
    win.setWindowTitle('Моя карта неба')
    box = QVBoxLayout(win)
    box.addWidget(QLabel('Видимые слои'))
    win.setStyleSheet('font-size:23px;padding:12px;')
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

    for key, label in [('border', 'Границы созвездий'), ('names', 'Названия созвездий'),
                       ('planets', 'Орбиты планет'), ('stars', 'Двойные звёзды')]:
        item = controls[key] = QCheckBox(label)
        box.addWidget(item)
        item.toggled.connect(lambda value, key=key: observe(key, value))
    win.resize(650, 400)
    win.show()
    QTimer.singleShot(90, lambda: record('ready'))
    return app.exec()


if __name__ == '__main__' and sys.argv[1:2] == ['--chart']:
    raise SystemExit(chart(Path(sys.argv[2])))
