"""Disposable owned dialog and child process with randomized controls."""
import sys,random,subprocess
from PySide6.QtWidgets import QApplication,QWidget,QDialog,QCheckBox,QPushButton,QVBoxLayout
app=QApplication([])
root=QWidget()
root.setWindowTitle('Studio')
layout=QVBoxLayout(root)
def setup(window):
    box=window.layout() or QVBoxLayout(window)
    for name in random.sample(['Captions','Night mode','Auto play'],3):
        box.addWidget(QCheckBox(name))
    window.resize(420,280)
    window.show()
    window.activateWindow()
def popup():
    global dialog
    if '--spawn' in sys.argv:
        dialog=subprocess.Popen([sys.executable,__file__,'--child'],stdout=subprocess.DEVNULL)
        print(dialog.pid,flush=True)
        return
    dialog=QDialog(root)
    dialog.setWindowTitle('Playback')
    setup(dialog)
def start():
    for label in random.sample(['Playback','Library','Recent'],3):
        button=QPushButton(label)
        layout.addWidget(button)
        if label=='Playback':
            button.clicked.connect(popup)
    root.resize(440,300)
    root.show()
    root.activateWindow()
if '--child' in sys.argv:
    setup(root)
else:
    start()
print(int(root.winId()),flush=True)
app.exec()
