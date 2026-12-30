"""Replay synthetic speech through the shipping overlay with no approval clicks."""
import json,sys,time,subprocess
from pathlib import Path
import transfer_check as test
from residency import pool


cases={
 'A':('Open calendar and then open map and then open notes and then open home',['Calendar','Map','Notes','Home']),
 'B':('Open calendar and then open map, actually open notes',['Calendar','Notes']),
 'C':('Open news',['News']),
 'D':('Switch to the music tab',['Music']),
 'E':('Which offer is the cheapest? Give the name and the price.',[]),
 'X':('Which offer is the cheapest? Give the name and the price.',[]),
 'U':('Открой календарь и затем открой архив, хотя нет, лучше открой журнал',['Календарь','Журнал']),
 'G':('Which offer is the cheapest? Give the name and the price.',[]),
 'Q':('Which offer is the cheapest? Give the name and the price.',[]),
 'N':('Do not open music',[]),
 'R':('Open calendar and then open map, no, cancel',[]),
}

def launch(key):
    if key in 'ABR':
        return test.start('tabs')
    cmd=([sys.executable,'src/vision_check.py','--window','--price']+(['--change'] if key=='X' else [])
         if key in 'EGQX' else ['powershell.exe','-NoProfile','-STA','-File','src/LiveWindow.ps1']
         +({'C':['-Changing'],'U':['-Russian']}.get(key,[])))
    p=subprocess.Popen(cmd,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL)
    try:
        for _ in range(120):
            h=test.win32gui.GetForegroundWindow()
            if h and test.win32process.GetWindowThreadProcessId(h)[1]==p.pid:
                time.sleep(.35)
                v=test.View(h)
                if v.valid():
                    return p,v
            time.sleep(.08)
        raise RuntimeError('No fixture')
    except BaseException:
        p.terminate()
        raise

def trial(key):
    phrase,expected=cases[key]
    lang='ru' if key=='U' else 'en'
    if panel.model.lang!=lang:
        panel.model=test.Model(lang)
    pcm=test.audio(lang,phrase)
    p,v=launch(key)
    actions=[]
    result=[]
    def on_update(s,status,detail,gate):
        if status.startswith('Observed change:'):
            actions.append(detail)
        if status=='Result':
            result.append(detail)
        if gate:
            result.append('Review required')
    def on_error(s,msg):
        result.append(msg)
    panel.events.update.connect(on_update)
    panel.events.error.connect(on_error)
    try:
        assert v.valid() and p.pid==v.pid
        mode={'E':'vision','X':'vision','G':'rai','Q':'qwen-vl'}.get(key,'live')
        next(a for a in panel.modes.actions() if a.data()==mode).setChecked(True)
        panel.begin(pcm)
        s=panel.session
        while not result and panel.session and time.perf_counter()-s.started<100:
            app.processEvents()
            time.sleep(.005)
        selected=[]
        if key not in 'EGQX':
            # A single incomplete accessibility traversal is inconclusive.
            # Require two consecutive independent checks after the worker stops.
            for attempt in range(6):
                if not v.valid():
                    break
                rows=v.snapshot()
                tabs=[r for r in rows if r['role']=='TabItem']
                current=[r['name'] for r in tabs if r.get('selected')]
                if len(current)==1:
                    if current==selected:
                        break
                    selected=current
                else:
                    selected=[]
                time.sleep(.06)
            else:
                selected=[]
        end=next((x['ms'] for x in s.trace if x['event']=='capture_end'),0)
        effects=[x['ms'] for x in s.trace if x['event']=='verified']
        ok=bool(result and v.valid() and not panel.gate)
        if key in 'EGQ':
            ok=ok and 'meadow' in result[0].lower() and '18' in result[0]
        elif key=='X':
            ok=ok and 'harbor' in result[0].lower() and '12' in result[0] and any(x['event']=='stale_visual' for x in s.trace)
        elif key in 'NR':
            ok=(ok and actions in ([[],['Calendar']] if key=='R' else [[]]) and 'Cancelled' in result[0]
                and selected==(actions or ['Home']))
        else:
            ok=ok and actions==expected and selected==expected[-1:]
        if key=='A':
            ok=ok and len([t for t in effects if t<end])>=2
        if key in 'BU':
            ok=ok and effects[0]<end and 'Correction' in result[0]
        voiced=max(i+len(pcm[i:i+640]) for i in range(0,len(pcm),640) if test.audioop.rms(pcm[i:i+640],2)>100)
        signal=end-round((len(pcm)-voiced)/32)
        if key=='A':
            ok=ok and len([t for t in effects if t<signal])>=2
        row=dict(case=key,phrase=phrase,signal=signal,stream=s.stream_final,beam=s.beam_final,goal=s.goal,
                 result=result,actions=actions,selected=selected,end=end,effects=effects,ok=ok)
        print(json.dumps(row,ensure_ascii=False),flush=True)
        Path('.local/live-'+key+'.json').write_text(json.dumps(dict(**row,events=s.trace),indent=2),encoding='utf8')
        return ok
    finally:
        panel.events.update.disconnect(on_update)
        panel.events.error.disconnect(on_error)
        panel.clear()
        p.terminate()
        p.wait()

if __name__=='__main__':
    app=test.QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel=test.Panel(app,True)
    panel.model=test.Model('en')
    if '--direct-ru' in sys.argv:
        from preferences import Prefs
        profile=Prefs(policy='direct',final='small')
        pool.configure(profile)
        panel.adopt(profile)
    if len(sys.argv)<2 or set(sys.argv[1])-set('GQ'):
        pool.prime()
    passed=[trial(key) for key in (sys.argv[1] if len(sys.argv)>1 else 'ABCDENR')]
    pool.release()
    sys.exit(0 if all(passed) else 1)
