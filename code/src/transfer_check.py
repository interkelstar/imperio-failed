"""Replay synthetic speech in isolated Windows UI providers. Test expectations stay here."""
import subprocess, time, sys, audioop, json, hashlib, os
from pathlib import Path
if '--baseline' in sys.argv:
    baseline=Path('.local/transfer-base/src').resolve()
    if not (baseline/'agent.py').is_file():
        raise FileNotFoundError(baseline)
    import speech  # Unchanged wrapper binds the repository-local DLL and asset root.
    if (baseline/'speech.py').read_text()!=Path('src/speech.py').read_text():
        raise ValueError('Different speech wrapper requires a fresh baseline')
    sys.path.insert(0,str(baseline))
from imperio import Panel, QApplication, Model
from perception import View, win32gui, win32process

cases=[
    ('desk','en','Open playback and enable shuffle',['Playback','Shuffle']),
    ('tabs','ru','Открой календарь и включи номера недель',['Calendar','Week numbers']),
    ('font','en','Turn on underline',['Underline']),
    ('desk','ru','Покажи историю',['History']),
    ('tabs','en','Show the map and turn on traffic',['Map','Traffic']),
    ('desk','ru','Открой субтитры и включи крупный текст',['Captions','Large text']),
    ('tabs','en','Switch to the tab for writing notes',['Notes']),
    ('font','ru','Включи зачёркивание',['Strikeout']),
    # Reserved until the runtime was frozen.
    ('color','en','Open the custom color editor',['Define Custom Colors >>']),
    ('tabs','ru','Открой карту и включи спутниковый вид',['Map','Satellite view']),
    ('desk','en','Show the library',['Library']),
    ('tabs','en','Open calendar and turn on holidays',['Calendar','Holidays']),
    ('desk','ru','Покажи библиотеку',['Library']),
    ('color','ru','Открой редактор цветов',['Define Custom Colors >>']),
    ('desk','en','Open captions and enable high contrast',['Captions','High contrast']),
    ('tabs','ru','Перейди на вкладку заметок',['Notes']),
]

def focus_fixture(process,prior):
    if win32gui.GetForegroundWindow()!=prior or process.poll() is not None:
        return
    candidates=[]
    def find(h,_):
        if win32gui.IsWindowVisible(h) and win32process.GetWindowThreadProcessId(h)[1]==process.pid:
            candidates.append(h)
    win32gui.EnumWindows(find,None)
    if len(candidates)==1 and win32gui.GetForegroundWindow()==prior:
        v=View(candidates[0])
        if v.pid==process.pid and process.poll() is None:
            v.api.ElementFromHandle(v.hwnd).SetFocus()

def start(kind):
    previous=win32gui.GetForegroundWindow()
    p=subprocess.Popen(['powershell.exe','-NoProfile','-STA','-File','src/TransferWindow.ps1',kind],
                        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for attempt in range(120):
            if attempt==22:
                focus_fixture(p,previous)
            time.sleep(.1)
            if p.poll() is not None:
                raise RuntimeError('fixture exited')
            h=win32gui.GetForegroundWindow()
            if h and win32process.GetWindowThreadProcessId(h)[1]==p.pid:
                time.sleep(.5)
                view=View(h)
                if view.valid():
                    return p,view
        raise RuntimeError('no fixture')
    except BaseException:
        p.terminate()
        p.wait()
        raise

if __name__=='__main__' and '--probe' in sys.argv:
    from agent import controls
    for kind in ['desk','tabs','font']:
        p,v=start(kind)
        try:
            t=time.perf_counter()
            rows=v.snapshot()
            print(kind,len(rows),round(1000*(time.perf_counter()-t)),v.private,
                  [(r['name'],r['role'],r['ops']) for r in controls(rows)][:12],flush=True)
        finally:
            p.terminate()
            p.wait()
    sys.exit()

def audio(lang,phrase):
    f=Path('.local/transfer-'+hashlib.sha256(phrase.encode()).hexdigest()[:16]+'.pcm')
    if not f.exists():
        if lang=='ru':
            from piper import PiperVoice
            voice=PiperVoice.load('.local/voice.onnx')
            pcm=audioop.ratecv(b''.join(x.audio_int16_bytes for x in voice.synthesize(phrase)),2,1,22050,16000,None)[0]
        else:
            import win32com.client as com
            voice=com.Dispatch('SAPI.SpVoice')
            stream=com.Dispatch('SAPI.SpMemoryStream')
            stream.Format.Type=18
            voice.AudioOutputStream=stream
            voice.Speak(phrase)
            pcm=bytes(stream.GetData())
        f.write_bytes(pcm)
    return f.read_bytes()

def trial(i,pcm,veto=False):
    kind,lang,phrase,expected=cases[i]
    panel.model=models[lang]
    p,v=start(kind)
    try:
        initial=v.snapshot()
        t=time.perf_counter()
        def now():
            return round(1000*(time.perf_counter()-t))
        times={}
        def event(s,status,detail,gate):
            if s is session and status.startswith('Observed change:'):
                times.setdefault('change',now())
        def error(s,message):
            if s is session:
                times['error']=message
        panel.events.error.connect(error)
        panel.events.update.connect(event)
        panel.begin(pcm)
        session=panel.session
        approved=[]
        result='timeout'
        while now()<30000:
            app.processEvents()
            if not panel.session or not v.valid() or p.poll() is not None:
                result=times.get('error','lost focus' if not v.valid() else 'interrupted')
                h=win32gui.GetForegroundWindow()
                pid=win32process.GetWindowThreadProcessId(h)[1] if h else 0
                times['focus_group']={0:'none',p.pid:'fixture',os.getpid():'overlay'}.get(pid,'other')
                break
            for name,condition in [('tree',session.observed),('partial',panel.transcript),
                                   ('end',session.done.is_set()),('final',session.finished.is_set())]:
                if condition:
                    times.setdefault(name,now())
            if panel.gate:
                times.setdefault('offer',now())
                label=panel.text.text()
                if label!=next(iter(expected[len(approved):]),None):
                    result='rejected '+label
                    break
                approved.append(label)
                panel.confirm.click()
            if 'Result' in panel.stage:
                result=panel.message
                break
            time.sleep(.004)
        times['total']=now()
        rows=v.snapshot() if v.valid() else []
        active=[r['name'] for r in rows if r.get('on')==1]
        if veto:
            page=not approved or approved==expected
        elif kind=='desk':
            page=any(r['role']=='Text' and r['name']==expected[0] and r['parent']==1 for r in rows)
            if not page:
                page=sum(r['role']=='Text' and r['name']==expected[0] for r in rows)>sum(
                    r['role']=='Text' and r['name']==expected[0] for r in initial)
        elif kind=='tabs':
            page=any(r['role']=='TabItem' and r['name']==expected[0] and r.get('selected') for r in rows)
        elif kind=='color':
            page=any(r['name']=='Add to Custom Colors' and r['enabled'] for r in rows) and not any(
                r['name']=='Add to Custom Colors' and r['enabled'] for r in initial)
        else:
            page=True
        ok=approved==expected and page and active==(expected if kind=='font' else expected[1:]) and result.startswith('Observed ')
        if veto:
            ok=(page and not active and not session.check_word and result in
                ('Cancelled','Stopped after first change','Declined','Early proposal expired','Request changed'))
        voiced=max(j+len(pcm[j:j+640]) for j in range(0,len(pcm),640) if audioop.rms(pcm[j:j+640],2)>100)
        offset=times['change']-times['end']+round((len(pcm)-voiced)/32) if 'change' in times and 'end' in times else None
        print(json.dumps(dict(id=i,app=kind,lang=lang,phrase=phrase,sha=hashlib.sha256(pcm).hexdigest(),
              expected=expected,approved=approved,page=page,on=active,ok=ok,goal=session.goal,draft=session.draft,
              result=result,after_signal=offset,rechecked=getattr(session,'rechecked',False),
              word_review=getattr(session,'check_word',False),
              **times),ensure_ascii=False),flush=True)
        return ok
    finally:
        panel.events.error.disconnect(error)
        panel.events.update.disconnect(event)
        panel.clear()
        p.terminate()
        p.wait()

if __name__=='__main__':
    from residency import pool
    app=QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel=Panel(app,True)
    panel.modes.actions()[0].setChecked(True)
    models={lang:Model(lang) for lang in ('ru','en')}
    ids=[int(x) for x in sys.argv[1:] if x!='--baseline'] or list(range(len(cases)))
    clips={i:audio(*cases[i][1:3]) for i in ids}
    for i in ids:
        if not pool.engine or pool.engine.proc.poll() is not None:
            pool.prime()
        trial(i,clips[i])
        time.sleep(.4)
    app.quit()
