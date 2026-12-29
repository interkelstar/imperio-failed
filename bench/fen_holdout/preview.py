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
    if board['style'] not in ('canvas','rail'):
        raise RuntimeError('Unknown preview layout')
    from PySide6.QtCore import QTimer, Qt
    from PySide6.QtWidgets import (QApplication,QCheckBox,QGridLayout,QGroupBox,QLabel,
                                   QListWidget,QPushButton,QVBoxLayout,QWidget)
    app = QApplication([])
    window = QWidget()
    window.setWindowTitle(board['title'])
    window.setStyleSheet('QWidget {font: 16px "Segoe UI"} QCheckBox {padding: 6px} '
                         'QListWidget::item {padding: 5px} QPushButton {padding: 7px}')
    canvas = board['style']=='canvas'
    color = '#175669' if canvas else '#774339'
    layout = QGridLayout(window)
    layout.setSpacing(12)
    heading = QLabel(board['heading'])
    heading.setStyleSheet(f'font: 600 21px "Segoe UI"; color: {color}; padding: 8px;')
    layout.addWidget(heading,0,0,1,2)
    label = QLabel()
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet(f'font: 22px "Segoe UI"; background: {color}; color: white; padding: 14px;')
    group = QGroupBox(board['section'])
    fields = QGridLayout(group)
    checks = {}
    rng = Random(seed)
    for pos,key in enumerate(rng.sample(list(board['checks']),len(board['checks']))):
        control = checks[key] = QCheckBox(board['checks'][key])
        control.setChecked(key in board['on'])
        fields.addWidget(control,*divmod(pos,2 if canvas else 1))
    sidebar = QWidget()
    column = QVBoxLayout(sidebar)
    expansion = QPushButton()
    options = QListWidget()
    options.setMinimumSize(240,172)
    order = rng.sample(list(board['choices']),len(board['choices']))
    options.addItems([board['choices'][k] for k in order])
    options.setCurrentRow(order.index(board['selected']))
    if canvas:
        column.addWidget(expansion)
        column.addWidget(options)
        layout.addWidget(group,1,0)
        layout.addWidget(label,2,0)
        layout.addWidget(sidebar,1,1,2,1)
    else:
        column.addWidget(options)
        column.addWidget(expansion)
        layout.addWidget(label,1,0,1,2)
        layout.addWidget(sidebar,2,0)
        layout.addWidget(group,2,1)
    layout.setColumnStretch(0,3 if canvas else 2)
    layout.setColumnStretch(1,2 if canvas else 3)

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
    window.setMinimumSize(784, 418)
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
