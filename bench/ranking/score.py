"""In-memory ranking only. No planner, model server, live UI or execution."""
import gc
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

import numpy as np
import onnxruntime as ort
import psutil
from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import FILES, ROOT, verify
from fixtures import CASES
from next_relevance import Encoder, clear_winner


class Cross:
    def __init__(self, path):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 3
        opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
        self.net = ort.InferenceSession(str(path), opts, providers=['CPUExecutionProvider'])
        self.tokens = Tokenizer.from_file(str(ROOT/'tokenizer.json'))
        self.tokens.enable_padding(pad_id=self.tokens.token_to_id('<pad>'), pad_token='<pad>')
        self.tokens.enable_truncation(max_length=256)

    def score(self, query, labels):
        pairs = self.tokens.encode_batch([(query, label) for label in labels])
        values = {'input_ids': [p.ids for p in pairs],
                  'attention_mask': [p.attention_mask for p in pairs],
                  'token_type_ids': [p.type_ids for p in pairs]}
        feed = {v.name: np.asarray(values[v.name], dtype=np.int64) for v in self.net.get_inputs()}
        logits = self.net.run(None, feed)[0]
        assert logits.shape == (len(labels), 1) and np.isfinite(logits).all()
        return logits[:, 0]


class Bi:
    def __init__(self, e5):
        self.encoder = Encoder(e5=e5)
        self.query, self.passage = ('query: ', 'passage: ') if e5 else ('', '')

    def score(self, query, labels):
        vectors = self.encoder.encode([self.query+query]+[self.passage+label for label in labels])
        return vectors[1:] @ vectors[0]


def describe(data):
    values = sorted(data)
    return [round(float(x), 2) for x in (median(values), values[ceil(.95*len(data))-1], values[-1])]


def summarize(method, rows):
    def counts(group):
        good = [r for r in group if r['rank']]
        bad = [r for r in group if not r['rank']]
        return dict(n=len(good), top=sum(r['rank'] == 1 for r in good),
                    two=sum(r['rank'] <= 2 for r in good),
                    accepted=sum(r['rank'] == 1 and r['pass'] for r in good),
                    wrong=sum(r['rank'] != 1 and r['pass'] for r in good),
                    unsupported=sum(r['pass'] for r in bad))
    data = {}
    for label in ('list', 'article', 'control', 'meaning', 'distractor', 'repair', 'missing', 'ambiguous'):
        data[label] = counts([r for c, r in zip(CASES, rows) if label in (c.scope, c.category)])
    data.update(total=counts(rows), latency=describe([r['ms'] for r in rows]),
                flips=sum(r['flip'] for r in rows), gate_flips=sum(r['gate_flip'] for r in rows),
                missed=[i for i, r in enumerate(rows) if r['rank'] and r['rank'] > 1],
                unsupported=[i for i, r in enumerate(rows) if not r['rank'] and r['pass']])
    print(method, json.dumps(data), flush=True)


def measure(model, method, floor, margin, shortlist=None):
    rows = []
    for i, c in enumerate(CASES):
        indices = list(range(len(c.choices))) if shortlist is None else shortlist[i]
        labels = [c.choices[j] for j in indices]
        start = clock()
        scores = model.score(c.speech, labels)
        cost = (clock()-start)*1000
        reverse = model.score(c.speech, labels[::-1])[::-1]
        order = [indices[k] for k in np.argsort(-scores, kind='stable')]
        best, other = int(scores.argmax()), int(reverse.argmax())
        passed = bool(clear_winner(scores, best, floor, margin))
        after = bool(clear_winner(reverse, other, floor, margin))
        rank = 0 if c.target is None else order.index(c.target)+1 if c.target in order else 6
        rows.append({'ms': cost, 'pass': passed, 'rank': rank, 'order': order,
                     'flip': best != other, 'gate_flip': passed != after})
    summarize(method, rows)
    return rows


def offline(event, _args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline benchmark')


def run():
    start = clock()
    for asset in FILES:
        verify(asset, ROOT/Path(asset).name)
    stages = [('mini', lambda: Bi(False), .40, .12), ('e5', lambda: Bi(True), .84, .04),
              ('q8', lambda: Cross(ROOT/'model_quint8_avx2.onnx'), 0., 1.),
              ('f32', lambda: Cross(ROOT/'model.onnx'), 0., 1.)]
    print('runtime', ort.__version__, 'cases', len(CASES), flush=True)
    for name, create, floor, margin in stages:
        t = clock()
        model = create()
        load = clock()-t
        model.score('Синтетический прогрев', ['Один', 'Два', 'Три', 'Четыре', 'Пять'])
        print(name, 'load_ms', round(1000*load), flush=True)
        rows = measure(model, name, floor, margin)
        if name == 'e5':
            short = [r['order'][:2] for r in rows]
            e5 = rows
        if name in ('q8', 'f32'):
            refined = measure(model, name+'-two', floor, margin, short)
            print(name, 'end_to_end', describe([a['ms']+b['ms'] for a,b in zip(e5,refined)]),
                  'rescued', [i for i, r in enumerate(refined) if r['rank']==1 and e5[i]['rank']!=1],
                  'lost', [i for i,r in enumerate(refined) if r['rank']!=1 and e5[i]['rank']==1],
                  flush=True)
        del model
        gc.collect()
    print('elapsed_s', round(clock()-start, 2),
          'peak_rss_mib', round(psutil.Process().memory_info().peak_wset/1048576))


if __name__ == '__main__':
    sys.addaudithook(offline)
    run()
