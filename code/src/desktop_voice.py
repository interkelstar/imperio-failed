"""Real provider voice checks. Only exact synthetic field/list gates may be scripted."""
import sys,json,time
from pathlib import Path
import transfer_check as test
from desktop_check import window,get_pattern
from residency import pool

def trial(v,phrase,expected,gate=None):
    assert v.valid()
    if 'garden' in expected:
        # Only the disposable provider's one inactive tab may be approved.
        gate=next(r['name'] for r in v.snapshot() if r['role']=='TabItem' and
                  r['name'].split(' - ')[0]=='Garden' and not r['selected'])
    results=[]
    labels=[]
    def update(s,status,detail,event):
        if status=='Result':
            results.append(detail)
    def error(s,msg):
        results.append(msg)
    clip=test.audio(panel.model.lang,phrase)
    panel.events.update.connect(update)
    panel.events.error.connect(error)
    try:
        panel.begin(clip)
        s=panel.session
        while not results and panel.session and time.perf_counter()-s.started<28:
            app.processEvents()
            if panel.gate:
                label=panel.text.text()
                labels.append(label)
                if label!=gate or len(labels)>1 or not v.valid():
                    break
                panel.confirm.click()
            time.sleep(.005)
        app.processEvents()
        assert v.valid()
        rows=v.snapshot()
        checks={
            'tab':any(r['role']=='TabItem' and r.get('selected') and r['name'].split(' - ')[0]=='Travel' for r in rows),
            'garden':any(r['role']=='TabItem' and r.get('selected') and r['name'].split(' - ')[0]=='Garden' for r in rows),
            'select':any(r['role']=='ListItem' and r.get('selected') and r['name']=='Music' for r in rows),
            'write':any(r['role']=='Edit' and r['name']=='Filter' and get_pattern(v.refs[r['id']],'Value').CurrentValue=='blue' for r in rows),
            'down':any(r['role'] in ('Document','List') and r.get('scroll',-1)>0 for r in rows),
            'up':any(r['role'] in ('Document','List') and r.get('scroll',-1)==0 for r in rows)}
        actions=[x['operation'] for x in s.trace if x['event']=='verified' and 'operation' in x]
        ok=bool(results and results[0].startswith('Verified') and all(checks[k] for k in expected)
                and actions==[{'up':'scroll','down':'scroll','garden':'tab'}.get(k,k) for k in expected])
        row=dict(app=kind,phrase=phrase,stream=s.stream_final,beam=s.beam_final,result=results,actions=actions,
                 scripted=bool(labels and labels==[gate]),ok=ok,events=s.trace)
        print({k:x for k,x in row.items() if k!='events'},'gates',len(labels),flush=True)
        return row
    finally:
        panel.events.update.disconnect(update)
        panel.events.error.disconnect(error)
        panel.clear()

if __name__=='__main__':
    app=test.QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel=test.Panel(app,True)
    panel.model=test.Model('en')
    next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
    pool.prime()
    data=[]
    for kind in (sys.argv[1:] or ['browser','explorer','sequence','ru']):
        if kind=='ru':
            panel.model=test.Model('ru')
            for kind in ('browser','explorer'):
                panel.visual.setChecked(kind=='browser')
                with window(kind) as (v,root):
                    data.append(trial(v,'Прокрути вниз',['down'],'↓'))
                    data.append(trial(v,'Прокрути вверх',['up'],'↑'))
            panel.model=test.Model('en')
            continue
        if kind=='sequence':
            with window('browser') as (v,root):
                panel.visual.setChecked(True)
                data.append(trial(v,'Switch to tab travel and then scroll down',['tab','down']))
            continue
        with window(kind) as (v,root):
            if kind=='browser':
                panel.visual.setChecked(True)
                data.append(trial(v,'Switch to tab travel',['tab'],'Travel'))
                data.append(trial(v,'Switch to tab garden',['garden']))
                data.append(trial(v,'Type blue into filter',['write'],'Filter  ←  blue'))
            else:
                panel.visual.setChecked(False)
                data.append(trial(v,'Select music',['select'],'Music'))
            data.append(trial(v,'Scroll down',['down']))
            data.append(trial(v,'Scroll up',['up']))
    pool.release()
    Path('.local/desktop.json').write_text(json.dumps(data,indent=2))
    sys.exit(0 if all(r['ok'] for r in data) else 1)
