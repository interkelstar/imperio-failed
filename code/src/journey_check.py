"""Synthetic speech on disposable processes. Never approve outside the expected fixture."""
import time,subprocess,sys,json
from pathlib import Path
import transfer_check as test
from residency import pool
from live_check_rt import launch
from focus import owner,user
from perception import View

cases={
 'holdout':('ru','В параметрах программы мне нужен ночной режим',['Preferences','Night theme'],['Night theme']),
 'revise':('ru','Зайди в параметры и включи звук, хотя нет, лучше включи сетку',['Preferences','Show grid'],['Show grid']),
 'follow':('en','Please go into preferences and enable sound effects',['Preferences','Show grid'],['Show grid']),
 'child':('en','Go into playback and enable captions',['Playback','Продолжить в новом окне на переднем плане?','Captions'],['Captions']),
 'lab':('ru','Мне хотелось бы зайти в настройки и включить звуковые эффекты',['Preferences','Sound effects'],['Sound effects']),
 'dialog':('en','Go into playback and enable captions',['Playback','Продолжить в новом окне на переднем плане?','Captions'],['Captions']),
 'image':('ru','Скажи пожалуйста какой вариант здесь самый дешёвый и сколько он стоит',[],[]),
 'tabs':('en','Open calendar and then open map and then open notes and then open home and then open calendar',[],['Calendar']),
 'edit':('en','Open calendar and then open map, actually open notes and then open home',[],['Home']),
 'new':('ru','Хочу видеть сетку, загляни в параметры и активируй её',['Preferences','Show grid'],['Show grid'])
}

def trial(case):
    lang,phrase,allowed,expected=cases[case]
    if panel.model.lang!=lang:
        panel.model=test.Model(lang)
    clip=test.audio(lang,phrase)
    second=test.audio(lang,'In that same section turn on the grid') if case=='follow' else None
    if case in ('tabs','edit','image'):
        p,v=launch('X' if case=='image' else 'A')
    else:
        program='journey_window' if case in ('child','dialog') else 'lab_window'
        previous=user.GetForegroundWindow()
        p=subprocess.Popen([sys.executable,'src/'+program+'.py']+(['--spawn'] if case=='child' else []),stdout=subprocess.PIPE)
        v=View(int(p.stdout.readline()))
        time.sleep(.5)
        if not v.valid() and v.pid==p.pid and user.GetForegroundWindow()==previous:
            try:
                v.api.ElementFromHandle(v.hwnd).SetFocus()
                time.sleep(.35)
            except Exception:
                p.terminate()
                p.wait()
                raise
    interrupted=[]
    child=None
    results=[]
    gates=[]
    def update(s,status,detail,event):
        if status=='Result':
            results.append(detail)
    panel.events.update.connect(update)
    try:
        assert v.valid() and p.pid==v.pid
        panel.begin(clip)
        s=panel.session
        while panel.session and not results and time.perf_counter()-s.started<62:
            app.processEvents()
            if second and len(gates)==1 and any(x['event']=='verified' for x in s.trace):
                interrupted=list(s.trace)
                old=s
                panel.begin(second)
                s=panel.session
                assert old.cancel.is_set() and s.prior and 'Preferences' in s.prior
                second=None
                continue
            if panel.gate:
                gates.append(panel.text.text())
                if case=='child' and len(gates)==2 and gates==allowed[:2]:
                    import psutil
                    child=psutil.Process(int(p.stdout.readline()))
                    assert child.ppid()==p.pid
                if gates!=allowed[:len(gates)] or owner(user.GetForegroundWindow())!=(child.pid if child else p.pid):
                    break
                panel.confirm.click()
            time.sleep(.005)
        h=user.GetForegroundWindow()
        assert owner(h)==(child.pid if child else p.pid)
        rows=View(h).snapshot()
        state=[r['name'] for r in rows if r.get('on')==1 or r.get('selected')]
        # Reject any unexpected checkbox or selected tab.
        ok=bool(results and gates==allowed and sorted(state)==sorted(expected))
        if case in ('child','dialog'):
            ok=ok and any(e['event']=='handoff' for e in s.trace)
        if case=='image':
            ok=ok and '12' in results[0] and 'harbor' in results[0].lower()
        if case=='tabs':
            end=next(e['ms'] for e in s.trace if e['event']=='capture_end')
            actions=[e['ms'] for e in s.trace if e['event']=='verified']
            ok=ok and len(actions)==5 and actions[0]<end
        if case=='edit':
            ok=ok and sum(e['event']=='verified' for e in s.trace)>=2
        record=dict(case=case,phrase=phrase,heard=s.goal,stream=s.stream_final,scripted=gates,final=state,result=results,ok=ok)
        print(record,flush=True)
        record['events']=list(s.trace)
        if interrupted:
            record['before_interruption']=interrupted
        Path('.local/journey-'+case+'.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
        return ok
    finally:
        panel.events.update.disconnect(update)
        panel.clear()
        if child and child.is_running() and child.ppid()==p.pid:
            child.terminate()
        p.terminate()
        p.wait()
if __name__=='__main__':
    app=test.QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel=test.Panel(app,True)
    panel.model=test.Model('ru')
    next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
    pool.prime()
    try:
        sys.exit(int(not all([trial(case) for case in (sys.argv[1:] or cases)])))
    finally:
        pool.release()
