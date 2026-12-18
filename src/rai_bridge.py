"""One-shot SDK subprocess, input over pipes, no application images on disk."""
from pathlib import Path
import subprocess,sys,json,os

class Isolated:
    def __init__(self,session):
        self.session=session

    def ask(self,question,image):
        root=Path(__file__).resolve().parents[1]
        rai=root/'.local/rai'
        sdk=rai/'image/PFiles64/RyzenAI/1.9.0'
        env=dict(os.environ,RYZEN_AI_INSTALLATION_PATH=str(sdk))
        env['PATH']=str(sdk/'deployment')+os.pathsep+os.environ['PATH']
        if self.session.cancel.is_set():
            raise InterruptedError()
        choice=self.session.mode if self.session.mode in ('rai','qwen-vl') else self.session.vision_backend
        backend='gemma' if choice=='rai' else 'stock'
        with subprocess.Popen([rai/'py/python.exe','-u',root/'src/rai_worker.py',backend,'--pipe'],
                              cwd=root,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW) as child:
            self.session.grounder=child
            try:
                if self.session.cancel.is_set():
                    raise InterruptedError()
                out,_=child.communicate(json.dumps(question).encode()+b'\n'+image,timeout=90)
                if child.returncode or self.session.cancel.is_set():
                    raise RuntimeError('SDK interrupted')
                return json.loads(next(line[8:] for line in out.splitlines() if line.startswith(b'IMPERIO ')))['answer']
            finally:
                if child.poll() is None:
                    child.kill()
                self.session.grounder=None
