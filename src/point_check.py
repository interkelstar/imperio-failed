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
fallback='--fallback' in sys.argv
panel.modes.actions()[0 if fallback else 2].setChecked(True)
voice=com.Dispatch('SAPI.SpVoice')
stream=com.Dispatch('SAPI.SpMemoryStream')
stream.Format.Type=18
voice.AudioOutputStream=stream
voice.Speak('Find the Meadow offer' if fallback else 'Find the preferences button')
args=['src/vision_check.py','--window','--price'] if fallback else ['src/lab_window.py']
p=subprocess.Popen([sys.executable]+args,stdout=subprocess.PIPE)
try:
    hwnd=int(p.stdout.readline())
    time.sleep(.6)
    view=View(hwnd)
    assert view.pid==p.pid and view.valid()
    panel.begin(bytes(stream.GetData()))
    t=time.perf_counter()
    while time.perf_counter()-t<80:
        app.processEvents()
        if panel.gate:
            assert fallback and view.valid() and view.pid==p.pid and 'Image preview' in panel.status.text()
            print('Approved image preview only')
            panel.confirm.click()
        if not panel.session or 'Result' in panel.status.text():
            break
        time.sleep(.02)
    print(panel.status.text(),panel.text.text())
    assert panel.session and panel.session.marker, 'No visual proposal'
    if panel.session and panel.session.marker:
        png,(x,y)=panel.session.marker
        l,t,r,b=win32gui.GetWindowRect(hwnd)
        a,c,d,e=(l,t,r,b) if fallback else next(i['box'] for i in view.snapshot() if i['name']=='Preferences')
        hit=(55<=x<=430 and 400<=y<=565) if fallback else (a<=l+x*(r-l)/1000<=d and c<=t+y*(b-t)/1000<=e)
        print(panel.session.goal,x,y,'inside',hit)
        assert hit
        panel.grab().save('.local/fallback.png' if fallback else '.local/point.png')
finally:
    panel.clear()
    p.terminate()
    p.wait()
