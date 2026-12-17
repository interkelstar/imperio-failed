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
if hasattr(panel,'early_review'):
    panel.early_review.setChecked('--no-early' not in sys.argv)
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
if '--long' in sys.argv:
    clip=Path('.local/extended.pcm')
    if not clip.exists():
        from piper import PiperVoice, SynthesisConfig
        voice=PiperVoice.load('.local/voice.onnx')
        signal=b''.join(x.audio_int16_bytes for x in voice.synthesize(
            'Открой настройки и включи звуковые эффекты, пожалуйста.',
            syn_config=SynthesisConfig(length_scale=1.18,noise_scale=.4)))
        clip.write_bytes(audioop.ratecv(signal,2,1,22050,16000,None)[0])
        del voice
pcm=clip.read_bytes()
print(hashlib.sha256(pcm).hexdigest(),len(pcm)/32,flush=True)
def trial(pcm,expected,delay=0,mode='normal'):
    p=subprocess.Popen([sys.executable,'src/lab_window.py'],stdout=subprocess.PIPE)
    record=None
    try:
        hwnd=int(p.stdout.readline())
        time.sleep(.6)
        view=View(hwnd)
        if p.poll() is not None or view.pid!=p.pid or not view.valid():
            raise RuntimeError('No fixture focus')
        t=time.perf_counter()
        observed=[]
        def record(session,status,detail,gate):
            if status.startswith('Observed change:'):
                observed.append(round(1000*(time.perf_counter()-t)))
        panel.events.update.connect(record)
        panel.begin(pcm)
        s=panel.session
        times={}
        approved=[]
        pending_since=None
        first_state=[]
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
            if observed and not first_state:
                state=view.snapshot()
                first_state.extend(r['name'] for r in state if r['role']=='Text')
            if panel.gate and pending_since is None:
                pending_since=ms
            if panel.gate and ms-pending_since>=delay:
                pending_since=None
                if p.poll() is not None or view.pid!=p.pid or not view.valid():
                    raise RuntimeError('Fixture lost')
                approved.append(panel.text.text())
                panel.confirm.click()
            if 'Result' in panel.status.text():
                break
            time.sleep(.004)
        toggled=[r['name'] for r in view.snapshot() if r.get('on')==1]
        success=approved==['Preferences',expected] and toggled==[expected] and 'Preferences' in first_state
        if mode=='cancel':
            success=not toggled and approved in ([],['Preferences'])
        times.update(case=mode,delay=delay)
        if observed:
            times['verified']=observed[0]
        times.update(total=ms,ok=success,controls=approved,speculated=s.speculated,goal=s.goal,draft=s.draft)
        if 'verified' in times and 'end' in times:
            times['post_ms']=times['verified']-times['end']
            voiced=max((i+len(pcm[i:i+640]) for i in range(0,len(pcm),640)
                        if audioop.rms(pcm[i:i+640],2)>100),default=len(pcm))
            times['after_signal_ms']=times['post_ms']+round((len(pcm)-voiced)/32)
        print(json.dumps(times,ensure_ascii=False),flush=True)
        return success
    finally:
        if record:
            panel.events.update.disconnect(record)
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
    passed.append(trial(pcm,'Sound effects',300 if '--delay' in sys.argv else 0))
    time.sleep(.5)
if '--matrix' in sys.argv:
    for label,filename,expected,delay in [
        ('hard','speed','Sound effects',0),('theme','asr-ru-1','Night theme',0),
        ('delay','clip2','Sound effects',300),('delay','clip2','Sound effects',300),
        ('extended','extended','Sound effects',0),('extended','extended','Sound effects',0),
        ('extended','extended','Sound effects',0),('cancel','clip2','',0)]:
        audio=Path('.local/'+filename+'.pcm').read_bytes()
        if label=='cancel':
            audio+=Path('.local/asr-ru-3.pcm').read_bytes()
        passed.append(trial(audio,expected,delay,label))
app.quit()
assert passed and all(passed)
