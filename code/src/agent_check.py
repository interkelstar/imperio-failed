"""Only the spawned inert fixture gets automatic approval."""
from perception import View
from local_ai import Engine
from agent import run
import sys,subprocess,time

def trial(engine,goal,expected):
    p=subprocess.Popen([sys.executable,'src/lab_window.py'],stdout=subprocess.PIPE)
    try:
        h=int(p.stdout.readline())
        time.sleep(.5)
        v=View(h)
        assert v.pid==p.pid
        start=time.perf_counter()
        def report(msg):
            print(round(1000*(time.perf_counter()-start)),msg,engine.ms,flush=True)
        approved=[]
        def authorize(row):
            approved.append(row['name'])
            return p.poll() is None and v.pid==p.pid
        result=run(v,engine,goal,lambda:p.poll() is None and v.valid(),authorize,report)
        rows=v.snapshot()
        success=any(r['name']==expected and (r.get('on')==1 or r['role']=='Text') for r in rows)
        success=success and approved==([expected] if expected=='Statistics' else ['Preferences',expected])
        print(result,success,approved,flush=True)
        return success
    finally:
        p.terminate()
        p.wait()

if __name__=='__main__':
    engine=Engine(sys.argv[1] if len(sys.argv)>1 else 'qwen3.5:4b')
    try:
        results=[trial(engine,*pair) for pair in [
            ('Go to the page that shows numerical usage metrics','Statistics'),
            ('Open preferences and enable the night theme','Night theme'),
            ('Открой настройки и включи звуковые эффекты','Sound effects')]]
        print(results)
        assert all(results)
    finally:
        engine.close()
