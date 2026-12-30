"""Inert UI target. Does not expose an agent protocol."""
import random
from PySide6.QtWidgets import QApplication,QWidget,QLabel,QPushButton,QCheckBox,QVBoxLayout
from PySide6.QtGui import QPixmap

app=QApplication([])
w=QWidget()
w.setWindowTitle('Atlas Workshop')
layout=QVBoxLayout(w)
title=QLabel('Workspace')
layout.addWidget(title)
prefs=QWidget()
options=QVBoxLayout(prefs)
def show_options():
    title.setText('Preferences')
    prefs.show()
def shuffle(words):
    return random.sample(words,len(words))
for word in shuffle(['Archive','Preferences','Statistics']):
    button=QPushButton(word)
    button.clicked.connect(show_options if word=='Preferences' else lambda checked=False,s=word:title.setText(s))
    layout.addWidget(button)
for word in shuffle(['Night theme','Sound effects','Show grid']):
    options.addWidget(QCheckBox(word))
layout.addWidget(prefs)
prefs.hide()
w.setStyleSheet('QWidget{font-size:18px} QPushButton {padding:8px}')
w.resize(440,440)
w.show()
w.activateWindow()
print(int(w.winId()),flush=True)
app.exec()
