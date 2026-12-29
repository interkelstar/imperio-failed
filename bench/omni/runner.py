"""Isolated decision-only benchmark. Never connect this model to an actuator."""
import base64
from collections import deque
from contextlib import contextmanager
import hashlib
import http.client
from io import BytesIO
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
from time import perf_counter as clock, sleep
import wave

import psutil
from next_child import keep_child_local
from next_startup_check import NetworkCheck

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT/'.local/d1-audio'
MODEL = HOME/'models/D1-Omni-2B-NPU2'
BIN = ROOT/'.local/next-decision/bin'
SHA = '946054fba46c5a702c74cecd1d75bbba46662d49e2a4b8a6d78df9c787a64ea6'


def verify(*, text_digest=None):
    def check(file, digest):
        with file.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest() != digest:
                raise RuntimeError('Invalid decision asset '+file.name)
    check(BIN/'flm.exe','90e1d1c4a555128e12095ff821b7ef82b97e2028d5beb1300820db910f714b2d')
    check(BIN/'d1o_npu.dll','70663de15ad04279e3046eb0d6e4d94b8b6660c455517d19cd98dc675ac6ed6b')
    if text_digest is None:
        home, model, digest = HOME, MODEL, SHA
    else:
        home = ROOT/'.local/d1-text'
        model, digest = home/'models/D1-2B-NPU2', text_digest
        check(BIN/'model_list.json','9e954654df820a308d24bbaf9c3e229a52ad01fd91b5ae4ecb5a0d54d71470d9')
    manifest = home/'MANIFEST.sha256'
    check(manifest,digest)
    for row in manifest.read_text('ascii').splitlines():
        sha,name = row.split()
        check(model/name,sha)


def asset(pcm):
    stream = BytesIO()
    with wave.open(stream, 'wb') as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(16000)
        sound.writeframes(pcm)
    return dict(type='audio', data='data:audio/wav;base64,'+
                base64.b64encode(stream.getvalue()).decode('ascii'))


@contextmanager
def serve(*, text_digest=None):
    if any((p.info['name'] or '').lower() in {'flm.exe','imperio.exe','llama-server.exe'}
           for p in psutil.process_iter(['name'])):
        raise RuntimeError('Concurrent model owner')
    verify(text_digest=text_digest)
    home = HOME if text_digest is None else ROOT/'.local/d1-text'
    decision = 'd1-omni:2b' if text_digest is None else 'd1:2b'
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port = sock.getsockname()[1]
    loopback = ('127.0.0.1',port)
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), FLM_DISABLE_UPDATE_CHECK='1',
               FLM_MODEL_PATH=str(home), HTTP_PROXY='http://127.0.0.1:1',
               HTTPS_PROXY='http://127.0.0.1:1', ALL_PROXY='http://127.0.0.1:1',
               NO_PROXY='localhost,127.0.0.1')
    if text_digest is not None:
        env.update({k: str(home) for k in ('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP')})
    start = clock()
    proc = subprocess.Popen([BIN/'flm.exe','serve','--decision',decision,'--host',loopback[0],
                             '--port',str(port)],cwd=home,env=env,stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    job = thread = None
    logs = deque(maxlen=32)
    def drain():
        for line in proc.stdout:
            logs.append(line[:240].decode('utf-8','replace').strip())
    try:
        job = keep_child_local(proc)
        thread = threading.Thread(target=drain)
        thread.start()
        child = psutil.Process(proc.pid)
        def listener():
            if proc.poll() is not None:
                raise RuntimeError('Decision helper exited '+str(proc.returncode))
            return any(c.status=='LISTEN' and tuple(c.laddr)==loopback for c in child.net_connections('tcp'))
        while not listener():
            if clock()-start > 90:
                raise TimeoutError('No listener')
            sleep(.1)
        print('listening_ms',round(1000*(clock()-start)), 'pid',proc.pid,flush=True)
        def query(data):
            conn = http.client.HTTPConnection(*loopback,timeout=60)
            try:
                conn.connect()
                if not listener():
                    raise RuntimeError('Lost listener')
                conn.request('POST','/v1/systemone',json.dumps(data,ensure_ascii=False).encode(),
                             {'Content-Type':'application/json'})
                response = conn.getresponse()
                if response.status != 200:
                    raise RuntimeError((response.status,response.read(420)))
                return json.load(response)
            finally:
                conn.close()
        yield child,query
    except Exception:
        print('probe failure',list(logs),flush=True)
        raise
    finally:
        if job is not None:
            job.Close()
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=10)
        if thread:
            thread.join(8)
        proc.stdout.close()


if __name__ == '__main__':
    assert sys.argv[1:]==['--smoke'] and sys.flags.isolated and sys.flags.dont_write_bytecode
    # Request format and adapter counters only. No scored input.
    from next_accel_probe import counters
    with NetworkCheck(psutil.Process()), serve() as (child,query):
        request = dict(state='An audio recording.',media=[asset(bytes(32000))],
                       questions=dict(speech=dict(type='noul',instructions='Do you hear speech?'),
                                      source=dict(type='choice',instructions='What is it?',
                                                  criteria={'voice':'Voice','other':'Other sound or silence'})))
        begin = clock()
        print('schema',query(request),'cold_ms',round(1000*(clock()-begin)),flush=True)
        with counters(child.pid) as sample:
            for _ in range(8):
                begin = clock()
                query(request)
                print('warm_ms',round(1000*(clock()-begin)),flush=True)
                sample()
        print('rss_mib',child.memory_info().rss//1048576)
