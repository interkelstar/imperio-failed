"""Private, short-lived FastFlowLM transport for Imperio."""
import base64
import http.client
import json
import socket
import psutil
import subprocess
import time
import threading
from pathlib import Path

class Engine:
    def __init__(self, model='qwen3.5:4b', diagnostic=False, session=None, on_start=None, context=4096):
        import os
        from preferences import LABELS,planners
        if model in LABELS and model not in planners():
            raise FileNotFoundError('Local model unavailable')
        env=dict(os.environ,FLM_DISABLE_UPDATE_CHECK='1',HTTPS_PROXY='http://127.0.0.1:1',HTTP_PROXY='http://127.0.0.1:1',
                 ALL_PROXY='http://127.0.0.1:1',NO_PROXY='localhost,127.0.0.1')
        for flag in ('FLM_LOG_RAW_OUTPUT','FLM_MINICPM_OCR_DUMP','FLM_MINICPM_V_DUMP'):
            env.pop(flag,None)
        self.model = model
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            self.port = sock.getsockname()[1]
        exe = Path.home()/'.cache/lemonade/bin/flm/npu/flm.exe'
        log = open('.local/vision.log','w') if diagnostic else subprocess.PIPE
        self.npu_lock=False
        self.proc = subprocess.Popen([exe,'serve',model,'-c',str(context),'--port',str(self.port),
            '--host','127.0.0.1','--prefix-slots','0','--prefix-cache-mb','0','-r','0'],
            env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        if not diagnostic:
            # Drain the child without persisting prompts or terminal output.
            def observe(stream):
                with stream:
                    for line in iter(stream.readline,b''):
                        if line.startswith(b'[') and line.rstrip().endswith(b']  NPU Locked!'):
                            self.npu_lock=True
                        del line
            threading.Thread(target=observe,args=(self.proc.stdout,),daemon=True).start()
        try:
            if on_start:
                on_start(self)
            if session:
                session.engine=self
            for _ in range(160):
                if session and session.cancel.is_set():
                    raise InterruptedError()
                if self.proc.poll() is not None:
                    raise RuntimeError('Local engine unavailable')
                try:
                    c = self.connection(1)
                    c.request('GET','/v1/models')
                    if c.getresponse().status==200:
                        c.close()
                        return
                except OSError:
                    time.sleep(.25)
            raise TimeoutError()
        except BaseException:
            self.close()
            raise

    def connection(self,timeout):
        if self.proc.poll() is not None:
            raise RuntimeError('Model exited')
        return http.client.HTTPConnection('127.0.0.1',self.port,timeout=timeout)

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait()

    def ask(self,prompt,png=None,limit=96):
        content = [{'type':'text','text':prompt}]
        if png:
            content.insert(0,{'type':'image_url','image_url':{'url':
                'data:image/png;base64,'+base64.b64encode(png).decode()}})
        body = dict(model=self.model,temperature=0,max_tokens=limit,
                    chat_template_kwargs={'enable_thinking':False},
                    messages=[dict(role='user',content=content)])
        start = time.perf_counter()
        c = self.connection(60)
        try:
            c.connect()
            if not any(x.laddr.port==self.port and x.status=='LISTEN'
                       for x in psutil.Process(self.proc.pid).net_connections('tcp')):
                raise RuntimeError('Unexpected server')
            c.request('POST','/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'})
            response = c.getresponse()
            if response.status!=200:
                raise RuntimeError('Inference failed '+str(response.status))
            obj = json.load(response)
        finally:
            c.close()
        self.ms = round(1000*(time.perf_counter()-start))
        self.usage = obj.get('usage',{})
        return obj['choices'][0]['message']['content'].strip()

if __name__=='__main__':
    from PIL import Image,ImageDraw,ImageFont
    import io,sys
    image=Image.new('RGB',(640,320),'white')
    d=ImageDraw.Draw(image)
    for i,word in enumerate(['Harbor    $37','Meadow    $18','Lighthouse    $64']):
        d.text((50,30+i*90),word,font=ImageFont.truetype('arial.ttf',40),fill='black')
    out=io.BytesIO()
    image.save(out,format='PNG')
    Path('.local/prices.png').write_bytes(out.getvalue())
    server=Engine(sys.argv[1] if len(sys.argv)>1 else 'qwen3.5:4b',True)
    try:
        for i in range(2):
            print(server.ask('Which offer is least expensive? Answer with its name and price only.',out.getvalue()),server.ms,server.usage)
    finally:
        server.close()
