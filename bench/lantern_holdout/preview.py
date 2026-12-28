"""Disposable UI. Reads a synthetic panel definition only, never trial goals."""
import json
import os
from pathlib import Path
from random import Random
import sys
import time


def main(path, seed):
    if not (sys.flags.isolated and sys.dont_write_bytecode and path.name == 'preview.jsonl'
            and path.parent == Path.cwd() and not path.exists()
            and path.parent.parent.name.startswith('lantern-trial-')
            and path.parent.parent.parent == Path(__file__).resolve().parents[2]/'.local'):
        raise RuntimeError('Invalid child context')
    board = json.loads(sys.stdin.buffer.read())
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import (QApplication, QCheckBox, QGridLayout, QGroupBox, QLabel,
                                   QListWidget, QPushButton, QVBoxLayout, QWidget)
    app = QApplication([])
    window = QWidget()
    window.setWindowTitle(board['title'])
    window.setStyleSheet('font: 17px "Segoe UI"; padding: 3px;')
    layout = QGridLayout(window)
    layout.addWidget(QLabel(board['heading']), 0, 0, 1, 2)
    group = QGroupBox(board['section'])
    layout.addWidget(group, 1, 0, 2, 1)
    fields = QVBoxLayout(group)
    checks = {}
    rng = Random(seed)
    for key in rng.sample(list(board['checks']), len(board['checks'])):
        control = checks[key] = QCheckBox(board['checks'][key])
        control.setChecked(key in board['on'])
        fields.addWidget(control)
    expansion = QPushButton()
    layout.addWidget(expansion, 1, 1)
    options = QListWidget()
    options.setMinimumSize(318, 221)
    order = rng.sample(list(board['choices']), len(board['choices']))
    options.addItems([board['choices'][k] for k in order])
    options.setCurrentRow(order.index(board['selected']))
    layout.addWidget(options, 2, 1)
    label = QLabel()
    layout.addWidget(label, 3, 0, 1, 2)

    def refresh():
        expansion.setText(board['open'] if options.isHidden() else board['close'])
        label.setText(board['choices'][order[options.currentRow()]])

    def write(event, transition=''):
        row = dict(t=time.perf_counter_ns(), event=event, transition=transition,
                   visible=window.isVisible() and window.windowHandle().isExposed(),
                   active=window.isActiveWindow(), pid=os.getpid(), hwnd=int(window.winId()),
                   checked=sorted(k for k, w in checks.items() if w.isChecked()),
                   legend=options.isVisible(), route=order[options.currentRow()],
                   label=label.text() == board['choices'][order[options.currentRow()]])
        with path.open('a', encoding='utf8', newline='\n') as stream:
            stream.write(json.dumps(row)+'\n')

    def changed(step):
        refresh()
        write('change', step)
        QTimer.singleShot(60, lambda: write('settle', step))

    def flip():
        reveal = options.isHidden()
        options.setVisible(reveal)
        changed('legend+' if reveal else 'legend-')

    options.setVisible(board['expanded'])
    refresh()
    for key, control in checks.items():
        control.toggled.connect(lambda on, k=key: changed(k+('+' if on else '-')))
    expansion.clicked.connect(flip)
    options.currentRowChanged.connect(lambda index: changed(order[index] if index >= 0 else 'clear'))
    next(iter(checks.values())).setFocus()
    window.setMinimumSize(746, 455)
    window.show()
    window.raise_()
    window.activateWindow()
    QTimer.singleShot(200, lambda: write('ready'))
    heartbeat = QTimer(interval=175)
    heartbeat.timeout.connect(lambda: write('sample'))
    heartbeat.start()
    QTimer.singleShot(120000, app.quit)
    return app.exec()


if __name__ == '__main__' and sys.argv[1:2] == ['--preview']:
    raise SystemExit(main(Path(sys.argv[2]).resolve(), int(sys.argv[3])))
