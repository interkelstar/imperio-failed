"""Synthetic-only measurements on unflushed production decoder states."""
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audio import conditions, scenes, offline, ROOT

os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                  TOKENIZERS_PARALLELISM='false')
sys.path.insert(0,str(ROOT/'src'))
HOME = ROOT/'.local/onset'
STEP = 1280


def clips(mode):
    from next_child import keep_child_local
    proc = subprocess.Popen([sys.executable,'-I','-B','-X','utf8',HERE/'audio.py',mode],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    job = None
    try:
        job = keep_child_local(proc)
        stream,_ = proc.communicate(timeout=640)
        assert not proc.returncode
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=6)
        if job:
            job.Close()
    for spec, raw in zip(conditions(mode),stream.splitlines(),strict=True):
        index, kind, _, _, gap, _ = spec
        i, k, prefix, digest, body = json.loads(raw)
        pcm = b64decode(body,validate=True)
        assert sha256(pcm).hexdigest() == digest and (index,kind) == (i,k)
        if mode == 'single':
            assert prefix is None and gap is None
            prefix = gap = -1
        else:
            assert 0 < prefix <= prefix+gap < len(pcm)/32
            if kind == 'yes':
                shared = pcm[:int((prefix+gap)*32)]
            if kind == 'no':
                assert len(shared) == int((prefix+gap)*32) and pcm.startswith(shared)
        yield i,kind,prefix,gap,pcm,digest


def representation(encoder,text,titles):
    unit, states = encoder.features(['query: '+text])
    assert states is not None
    words = states[0][3:-1]
    if not len(words):
        words = states[0][-1:]
    tokens = words / np.maximum(np.linalg.norm(words,axis=1,keepdims=True),1e-8)
    similarity = tokens @ titles.T
    scores = np.stack((titles @ unit[0], similarity.max(0),similarity.mean(0),
                       similarity[-4:].mean(0),similarity[-1]),axis=1)
    return np.concatenate((unit[0],words[-4:].mean(0))), scores


def capture(model,encoder,titles,pcm):
    from next_giga import DesktopDecoder
    features = []
    fusion = model.language_fusion
    def emitted(module, args, result):
        frames = result if fusion is not None else result[0]
        if frames.shape[-1]:
            features.append(frames[0].mean(-1).cpu().numpy().copy())
    hook = (fusion if fusion is not None else model.encoder).register_forward_hook(emitted)
    try:
        since = clock()
        decoder = DesktopDecoder(model)
        setup = (clock()-since)*1000
        stamps, transcript, rows, links = [], [], [], []
        previous, speech, evidence = '', np.zeros(768), np.zeros((6,5))
        with torch.inference_mode():
            for n in range(STEP,len(pcm)+1,STEP):
                t = clock()
                count = len(features)
                text = decoder.feed(pcm[n-STEP:n]).strip()
                lexical, complete = decoder.markers()
                ms = (clock()-t)*1000 + (setup if n==STEP else 0)
                start = clock()
                change = text != previous
                arrived = count != len(features)
                assert len(features)-count in (0,1) and (not change or arrived)
                if arrived:
                    if change:
                        speech,evidence = representation(encoder,text,titles)
                    grow = bool(change and previous and text.startswith(previous))
                    tail = len(text)-complete
                    rows.append(np.concatenate((speech,features[-1],
                        [int(change),int(grow),min(1,tail/12),min(1,(n//2-lexical)/16000)])))
                    links.append(evidence)
                    transcript.append(text)
                    previous = text
                stamps.append((n//32,ms,(clock()-start)*1000,int(arrived)))
    finally:
        hook.remove()
    return dict(x=np.asarray(rows,'f'),links=np.asarray(links,'f'),
                text=np.asarray(transcript),ticks=np.asarray(stamps))


def collect(mode):
    start = clock()
    records = list(clips(mode))
    print(mode, 'rendered', len(records), 'seconds', round(clock()-start,2), flush=True)
    from next_giga import load, DesktopDecoder
    model = load(desktop=True)
    global torch, np
    import torch
    import numpy as np
    from next_relevance import Retrieval
    warm = DesktopDecoder(model)
    for _ in range(12):
        warm.feed(bytes(STEP))
    warm.finish()
    assert warm.stream.future_context_ms == 160
    encoder = Retrieval()
    pages = scenes(mode != 'train')
    root = HOME/mode
    assert HOME.resolve() == HOME
    root.mkdir(exist_ok=False, parents=True)
    print(mode, 'loaded', round(clock()-start,2), flush=True)
    log = []
    for i,kind,prefix,gap,pcm,digest in records:
        if kind == 'yes':
            t = clock()
            titles = encoder.encode(['passage: '+name for name in pages[i]['titles']])
            context = (clock()-t)*1000
        result = capture(model,encoder,titles,pcm)
        file = root/f'{i}-{kind}.npz'
        np.savez(file,**result)
        log.append(dict(scene=i,kind=kind,end=len(pcm)/32,first=prefix,gap=gap,
                        sha256=digest,context_ms=context,name=file.name,
                        archive=sha256(file.read_bytes()).hexdigest()))
        if kind == 'other':
            print(mode, i, round(clock()-start,2), flush=True)
    manifest = root/'index.json'
    manifest.write_text(json.dumps(log),encoding='utf8')
    print(mode, 'complete', round(clock()-start,2), sha256(manifest.read_bytes()).hexdigest())


if __name__ == '__main__':
    sys.addaudithook(offline)
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'
    assert sys.argv[1:] in (['train'], ['held'], ['single'])
    collect(sys.argv[1])
