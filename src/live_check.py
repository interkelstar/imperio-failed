"""Speech -> real overlay gates -> independent process -> UIA verification."""
from imperio import Panel,QApplication,Model
from perception import View
from speech import ROOT
from piper import PiperVoice
import time,subprocess,sys,audioop

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.model=Model('ru')
panel.modes.actions()[0].setChecked(True)
voice=PiperVoice.load(str(ROOT/'.local/voice.onnx'))
pcm=audioop.ratecv(b''.join(x.audio_int16_bytes for x in voice.synthesize(
    'Открой настройки и включи звуковые эффекты')),2,1,22050,16000,None)[0]
p=subprocess.Popen([sys.executable,'src/lab_window.py'],stdout=subprocess.PIPE)
try:
    hwnd=int(p.stdout.readline())
    time.sleep(.6)
    view=View(hwnd)
    assert view.pid==p.pid and view.valid()
    t=time.perf_counter()
    panel.begin(pcm)
    seen=set()
    approved=[]
    while time.perf_counter()-t<65:
        app.processEvents()
        if not panel.session:
            print(panel.status.text(),panel.text.text())
            break
        if panel.status.text() not in seen:
            print(round(time.perf_counter()-t,2),panel.status.text(),panel.text.text(),flush=True)
            seen.add(panel.status.text())
        if panel.gate:
            assert p.poll() is None and view.valid() and view.pid==p.pid
            approved.append(panel.text.text())
            panel.confirm.click()
        if 'Result' in panel.status.text():
            break
        time.sleep(.01)
    print(approved)
    assert approved==['Preferences','Sound effects']
    assert [r['name'] for r in view.snapshot() if r.get('on')==1]==['Sound effects']
    print('PASS')
finally:
    panel.clear()
    p.terminate()
    p.wait()
