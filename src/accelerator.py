"""Isolated synthetic benchmark, never called from the assistant."""
import subprocess as sp, json, time, urllib.request, pathlib
home = pathlib.Path.home()
prompt = "Return just one label from second_pdf, latest_pdf, downloads, bluetooth, unknown for: Open downloads and show the latest PDF, actually the second latest PDF."
if __name__ == "__main__":
    flm = home/'.cache/lemonade/bin/flm/npu/flm.exe'
    with open('.local/flm.log','w') as log:
        proc = sp.Popen([flm,'serve','qwen3-it:4b','-c','2048','--port','53127','--host','127.0.0.1'],stdout=log,stderr=log)
        try:
            api = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            url='http://127.0.0.1:53127/v1/'
            for i in range(120):
                if proc.poll() is not None:
                    raise RuntimeError(proc.returncode)
                try:
                    api.open(url+'models',timeout=1).close()
                    break
                except OSError:
                    time.sleep(.25)
            for i in range(4):
                data=json.dumps(dict(model='qwen3-it:4b',messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=16)).encode()
                t=time.perf_counter()
                r=json.load(api.open(urllib.request.Request(url+'chat/completions',data,{'Content-Type':'application/json'}),timeout=30))
                print(round(1000*(time.perf_counter()-t)),r['choices'][0]['message']['content'], r.get('usage'))
        finally:
            proc.terminate()
            proc.wait()
