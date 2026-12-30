"""Disposable real Windows providers. Keep all test content local."""
import sys,time,tempfile,subprocess
from contextlib import contextmanager
from pathlib import Path
from perception import View,win32gui as gui,win32process,get_pattern
from focus import owner

@contextmanager
def window(kind,page=None):
    with tempfile.TemporaryDirectory(prefix='ImperioLab-',ignore_cleanup_errors=True) as folder:
        root=Path(folder)
        nonce=root.name
        previous=gui.GetForegroundWindow()
        if kind=='browser':
            for title in ('Garden','Travel'):
                (root/(title+'.html')).write_text(page or '<!doctype html><title>'+title+'</title><h1>'+title+'</h1>'
                    '<label>Filter <input type="text"></label><button onclick="this.textContent=&quot;Expanded&quot;">Details</button>'+
                    ''.join('<p style="font:24px Segoe UI">Exhibit '+str(i)+'</p>' for i in range(80)))
            proc=subprocess.Popen([r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                '--user-data-dir='+str(root/'profile'),'--disable-background-networking','--disable-sync',
                '--no-first-run','--no-default-browser-check','--disable-default-apps','--disable-extensions',
                '--host-resolver-rules=MAP * ~NOTFOUND',
                (root/'Garden.html').as_uri(),(root/'Travel.html').as_uri()])
        else:
            for i in range(70):
                (root/('Report '+str(i)+'.txt')).touch()
            (root/'Music').mkdir()
            (root/'Science').mkdir()
            subprocess.Popen(['explorer.exe','/n,',str(root)])
        h=None
        try:
            for attempt in range(120):
                a=gui.GetForegroundWindow()
                if attempt==18 and a==previous:
                    # Only request initial focus on a uniquely owned fixture,
                    # before starting speech. Never recover focus mid-session.
                    candidates=[]
                    def match(handle,_):
                        if gui.IsWindowVisible(handle) and (
                                (kind=='browser' and owner(handle)==proc.pid and gui.GetClassName(handle).startswith('Chrome_WidgetWin'))
                                or (kind=='explorer' and gui.GetClassName(handle)=='CabinetWClass' and nonce in gui.GetWindowText(handle))):
                            candidates.append(handle)
                    gui.EnumWindows(match,None)
                    if len(candidates)==1 and gui.GetForegroundWindow()==previous:
                        temp=View(candidates[0])
                        temp.api.ElementFromHandle(temp.hwnd).SetFocus()
                if a and (owner(a)==proc.pid if kind=='browser' else
                          gui.GetClassName(a)=='CabinetWClass' and nonce in gui.GetWindowText(a)):
                    h=a
                    break
                time.sleep(.1)
            if not h:
                raise RuntimeError('No foreground fixture '+kind)
            time.sleep(1.3)
            v=View(h)
            assert v.valid()
            yield v,root
        finally:
            if h and gui.IsWindow(h) and (owner(h)==proc.pid if kind=='browser' else nonce in gui.GetWindowText(h)):
                gui.PostMessage(h,0x10,0,0)
            if kind=='browser':
                try:
                    proc.wait(6)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait()
            time.sleep(.45)

def probe(v):
    start=time.monotonic()
    rows=v.snapshot()
    print('tree',len(rows),v.private,round((time.monotonic()-start)*1000),flush=True)
    for r in rows:
        if r['role'] in ('TabItem','Tab','List','Document','Edit','DataGrid') or 'Scroll' in r['ops'] or r['name'] in ('Music','Science','Details','Filter'):
            item=v.refs[r['id']]
            info=''
            if 'Scroll' in r['ops']:
                pat=get_pattern(item,'Scroll')
                info=(pat.CurrentVerticallyScrollable,pat.CurrentVerticalScrollPercent,pat.CurrentVerticalViewSize)
            safe=r['name'] if r['name'] in ('Music','Science','Details','Filter','Garden','Travel') else '-'
            print(r['id'],r['parent'],r['role'],safe,r['ops'],r.get('selected'),info,r['box'],flush=True)
if __name__=='__main__':
    for kind in ('browser','explorer'):
        with window(kind) as (v,root):
            probe(v)
