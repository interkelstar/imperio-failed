"""Fixed PCM, disposable randomized UI, real inference. Run from repository root."""
import sys, time, subprocess, json, hashlib, audioop
from pathlib import Path
if '--baseline' in sys.argv:
    if not Path('.local/baseline/agent.py').is_file():
        raise RuntimeError('Missing baseline source snapshot')
    sys.path.insert(0,str(Path('.local/baseline').resolve()))
from imperio import Panel,QApplication,Model
from perception import View


app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
panel.model=Model('ru')
panel.modes.actions()[0].setChecked(True)
clip=Path('.local/speed.pcm' if '--hard' in sys.argv else '.local/clip2.pcm')
if not clip.exists():
    from piper import PiperVoice, SynthesisConfig
    voice=PiperVoice.load('.local/voice.onnx')
    config=SynthesisConfig() if '--hard' in sys.argv else SynthesisConfig(length_scale=1.18,noise_scale=.4)
    signal=b''.join(x.audio_int16_bytes for x in voice.synthesize('Открой настройки и включи звуковые эффекты',syn_config=config))
    clip.write_bytes(audioop.ratecv(signal,2,1,22050,16000,None)[0])
    del voice
pcm=clip.read_bytes()
print(hashlib.sha256(pcm).hexdigest(),len(pcm)/32,flush=True)
def trial():
    p=subprocess.Popen([sys.executable,'src/lab_window.py'],stdout=subprocess.PIPE)
    try:
        hwnd=int(p.stdout.readline())
        time.sleep(.6)
        view=View(hwnd)
        if p.poll() is not None or view.pid!=p.pid or not view.valid():
            raise RuntimeError('No fixture focus')
        t=time.perf_counter()
        panel.begin(pcm)
        s=panel.session
        times={}
        approved=[]
        while time.perf_counter()-t<50:
            app.processEvents()
            ms=round(1000*(time.perf_counter()-t))
            if not panel.session:
                break
            for key,condition in [('tree',s.observed),('partial',panel.transcript),('end',s.done.is_set()),
                                  ('final',s.finished.is_set()),('offer',panel.gate),
                                  ('verified','Observed change:' in panel.status.text())]:
                if condition:
                    times.setdefault(key,ms)
            if panel.gate:
                if p.poll() is not None or view.pid!=p.pid or not view.valid():
                    raise RuntimeError('Fixture lost')
                approved.append(panel.text.text())
                panel.confirm.click()
            if 'Result' in panel.status.text():
                break
            time.sleep(.004)
        success=approved==['Preferences','Sound effects'] and [r['name'] for r in view.snapshot() if r.get('on')==1]==['Sound effects']
        times.update(total=ms,ok=success,controls=approved,speculated=s.speculated,goal=s.goal,draft=s.draft)
        if 'verified' in times:
            times['post_ms']=times['verified']-times['end']
        print(json.dumps(times,ensure_ascii=False),flush=True)
        return success
    finally:
        panel.clear()
        p.terminate()
        p.wait()

if '--prime' in sys.argv:
    from residency import pool
    t=time.perf_counter()
    pool.prime()
    print('prime ms',round(1000*(time.perf_counter()-t)),flush=True)
passed=[]
for i in range(int(sys.argv[1])):
    passed.append(trial())
    time.sleep(.5)
app.quit()
assert passed and all(passed)
