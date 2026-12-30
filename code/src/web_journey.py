"""Fresh, randomized local document in a temporary Chrome profile."""
import json,random,time,sys
from pathlib import Path
from desktop_check import window,gui
import transfer_check as test
from residency import pool

def page():
    labels=random.sample(['Navigation','Reading aids','Appearance'],3)
    items=random.sample(['Large icons','Line numbers','Highlight links'],3)
    html='<title>Notebook</title><h1>Notebook</h1>'
    for name in labels:
        html+='<button onclick="reveal(this)">'+name+'</button>'
    html+='<section hidden>'+''.join('<label><input type=checkbox onchange="audit(this)">'+x+'</label>' for x in items)
    return html+"""</section><script>
    function reveal(el){
      if(el.innerText==='Reading aids')setTimeout(()=>document.querySelector('section').hidden=false,180)
    }
    function audit(el){document.title=el.parentNode.innerText+' '+el.checked}
    </script>"""

def run(v,folder=False):
    phrase='Please bring up the reading aids and turn on line numbers'
    allowed=['Reading aids','Line numbers']
    if folder:
        phrase='Please highlight the folder called science'
        allowed=['Science']
    panel.begin(test.audio('en',phrase))
    s=panel.session
    approvals=[]
    while panel.session and time.perf_counter()-s.started<58:
        app.processEvents()
        if panel.gate:
            approvals.append(panel.text.text())
            if not v.valid() or approvals!=allowed[:len(approvals)]:
                break
            panel.confirm.click()
        if panel.stage=='Result':
            break
        time.sleep(.005)
    assert v.valid()
    checked=[r['name'] for r in v.snapshot() if r['role']=='CheckBox' and r.get('on')==1]
    ok=approvals==allowed and checked==['Line numbers'] and gui.GetWindowText(v.hwnd).startswith('Line numbers true')
    data=dict(case='chrome',phrase=phrase,heard=s.goal,scripted=approvals,final=checked,ok=ok)
    if folder:
        selected=[r['name'] for r in v.snapshot() if r['role']=='ListItem' and r.get('selected')]
        ok=approvals==allowed and selected==allowed
        data.update(case='explorer',final=selected,ok=ok)
    print(data,flush=True)
    data['events']=list(s.trace)
    Path('.local/journey-'+data['case']+'.json').write_text(json.dumps(data,indent=2))
    panel.clear()
    return ok

if __name__=='__main__':
    app=test.QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel=test.Panel(app,True)
    panel.model=test.Model('en')
    next(a for a in panel.modes.actions() if a.data()=='live').setChecked(True)
    pool.prime()
    try:
        with window('browser',page()) as (v,_):
            ok=run(v)
        with window('explorer') as (v,_):
            sys.exit(int(not run(v,True) or not ok))
    finally:
        pool.release()
