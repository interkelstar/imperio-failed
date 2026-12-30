"""Verify the development graph against a pinned report, then run one utterance at a time."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def load(identity):
    home,model,pin = identity.split('/')
    assert (home.startswith('frames-') and home[7:].isdigit() and model in ('fp32','int8'))
    lab = ROOT/'.local'
    folder = lab/home
    info = folder/'report.json'
    assert folder.resolve()==folder and digest(info)==pin
    meta = json.loads(info.read_bytes())
    report = meta[model]
    for suffix in ('.bin','.onnx'):
        name = model+suffix
        assert digest(folder/name)==report['files'][name]['sha256']
    tokenizer = lab/'nli-lab/russian/tokenizer.json'
    assert digest(tokenizer)=='996fa12f26e0e0874f8af6eee635885db2ee83caa7267e8c9853ac70e6af2b9c'
    import numpy as np
    import onnxruntime as rt
    from tokenizers import Tokenizer
    import psutil
    process = psutil.Process()
    old = process.memory_info().private
    begin = time.perf_counter()
    tok = Tokenizer.from_file(str(tokenizer))
    tok.no_truncation()
    tok.no_padding()
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    opts.enable_cpu_mem_arena = False
    session = rt.InferenceSession(str(folder/(model+'.onnx')),opts,providers=['CPUExecutionProvider'])
    assert session.get_providers()==['CPUExecutionProvider']
    print(identity,'load_ms',round(1000*(time.perf_counter()-begin),1),
          'private_delta_mb',round((process.memory_info().private-old)/2**20,2),flush=True)

    def norm(x):
        e = np.exp(x-x.max())
        return (e/e.sum()).tolist()

    def predict(text):
        e = tok.encode(text)
        assert not e.overflowing and len(e.ids)<=160
        p,a,t = session.run(['p','a','t'],{'input_ids':np.array([e.ids],dtype='int64')})
        assert all(np.isfinite(v).all() for v in (p,a,t))
        indexes = []
        for lo,hi in e.offsets:
            while lo<hi and text[lo].isspace():
                lo+=1
            indexes.append(text[:lo].count(' ') if lo<hi else -1)
        n = len(text.split())
        assert set(indexes)==set(range(-1,n))
        idx = np.array(indexes)
        roles = [int(p[0,idx==k].mean(0).argmax()) for k in range(n)]
        return roles,norm(a[0]),norm(t[0])

    return predict
