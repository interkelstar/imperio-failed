"""Check the visual worker against the actual window geometry without clicking."""
from imperio import Panel,QApplication,Model
from perception import View,win32gui
import sys,time,subprocess
import pywin32_bootstrap
import win32com.client as com

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.model=Model('en')
panel.modes.actions()[2].setChecked(True)
voice=com.Dispatch('SAPI.SpVoice')
stream=com.Dispatch('SAPI.SpMemoryStream')
stream.Format.Type=18
voice.AudioOutputStream=stream
voice.Speak('Find the preferences button')
p=subprocess.Popen([sys.executable,'src/lab_window.py'],stdout=subprocess.PIPE)
try:
    hwnd=int(p.stdout.readline())
    time.sleep(.6)
    view=View(hwnd)
    assert view.pid==p.pid and view.valid()
    panel.begin(bytes(stream.GetData()))
    t=time.perf_counter()
    while time.perf_counter()-t<80:
        app.processEvents()
        if not panel.session or 'Result' in panel.status.text():
            break
        time.sleep(.02)
    print(panel.status.text(),panel.text.text())
    if panel.session and panel.session.marker:
        png,(x,y)=panel.session.marker
        l,t,r,b=win32gui.GetWindowRect(hwnd)
        a,c,d,e=next(i['box'] for i in view.snapshot() if i['name']=='Preferences')
        print(panel.session.goal,x,y,'inside',a<=l+x*(r-l)/1000<=d and c<=t+y*(b-t)/1000<=e)
        panel.grab().save('.local/point.png')
finally:
    panel.clear()
    p.terminate()
    p.wait()
