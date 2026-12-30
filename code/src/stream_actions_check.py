"""Synthetic speech on disposable real windows, with no approval injection."""
from desktop_check import window
from transfer_check import QApplication,Panel,Model,audio
from preferences import Prefs
from residency import pool
from unittest.mock import patch
from effects import added_tab
import sys,time

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
panel=Panel(app,True)
next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
models={}
page="""<meta charset=utf-8><title>Workshop</title>
<button onclick="this.textContent='Listening'">Музыка</button>
<label><input type=checkbox>Сетка</label>
<label>Filter<input type=text></label>"""
cases={
 'release':('ru','Открой новую вкладку','direct'),
 'qualified':('ru','Открой новую вкладку в хроме','balanced'),
 'tab':('ru','Открой новую вкладку','balanced'),
 'chain':('ru','Открой новую вкладку и затем прокрути вниз','balanced'),
 'pair':('ru','Включи сетку и затем нажми кнопку музыка','direct'),
 'veto':('ru','Не открывай новую вкладку','direct'),
 'click':('ru','Нажми кнопку музыка','direct'),
 'toggle':('ru','Включи сетку','direct'),
 'list':('en','Select science','direct'),
 'scroll':('en','Scroll down','balanced'),
 'write':('en','Type green into filter','direct'),
}
def run(case):
    lang,phrase,policy=cases[case]
    profile=Prefs(policy=policy,lang=lang,final='small' if lang=='ru' else 'asr')
    pool.configure(profile)
    panel.adopt(profile)
    if lang not in models:
        models[lang]=Model(lang)
    panel.model=models[lang]
    if not pool.engine or not pool.revision:
        pool.prime()
    pcm=audio(lang,phrase)
    with window('explorer' if case=='list' else 'browser',page if case in ('click','toggle','write','pair') else None) as (v,_):
        before=v.snapshot()
        panel.begin(pcm+bytes(0 if case in ('chain','release') else 64000))
        s=panel.session
        while panel.session and time.perf_counter()-s.started<15:
            app.processEvents()
            if panel.gate or panel.stage=='Result':
                break
            time.sleep(.005)
        assert v.valid()
        after=v.snapshot()
        events=[(e['event'],e['ms']) for e in s.trace]
        actions=[ms for event,ms in events if event=='dispatch']
        end=next((ms for event,ms in events if event=='capture_end'),0)
        checked=[ms for event,ms in events if event=='verified']
        ok=not panel.gate and len(actions)==len(checked)==1 and actions[0]<end
        if case=='release':
            ok=not panel.gate and len(actions)==len(checked)==1
        if case in ('tab','chain','veto','qualified','release'):
            tabs=lambda rows:[r for r in rows if r['role']=='TabItem']
            if case=='veto':
                ok=not actions and not panel.gate and len(tabs(after))==len(tabs(before))
            else:
                ok=ok and added_tab(tabs(before),tabs(after))
        elif case=='pair':
            ok=(not panel.gate and len(actions)==len(checked)==2 and actions[0]<end and
                any(r.get('on')==1 for r in after) and any(r['name']=='Listening' for r in after))
        elif case=='click':
            ok=ok and any(r['name']=='Listening' for r in after)
        elif case=='toggle':
            ok=ok and any(r.get('on')==1 for r in after)
        elif case=='list':
            ok=ok and [r['name'] for r in after if r['role']=='ListItem' and r.get('selected')]==['Science']
        elif case=='scroll':
            ok=ok and any(r.get('scroll',0)>0 for r in after)
        elif case=='write':
            from perception import get_pattern
            ok=ok and any(r['role']=='Edit' and r['name']=='Filter' and get_pattern(v.refs[r['id']],'Value').CurrentValue=='green' for r in after)
        print(case,('FIRST_STEP' if case=='chain' else 'PASS') if ok else 'FAIL',s.stream_final,'/',s.beam_final,'audio',len(pcm)//32,'end',end,'dispatch',actions,'verified',checked,panel.message,flush=True)
        if case=='release':
            print('timeline',[(a,t) for a,t in events if a not in ('ui','unchanged')])
        if not ok:
            print('details',s.draft,[r['name'] for r in before if r['role'] in ('CheckBox','Button','Edit','ListItem')][:26],[(a,t) for a,t in events if a not in ('ui','unchanged')],flush=True)
        panel.clear()
        return ok
try:
    with patch('audio.sd.RawInputStream',side_effect=AssertionError('No microphone')):
        results=[run(c) for c in sys.argv[1:] or cases]
        sys.exit(int(not all(results)))
finally:
    pool.release()
