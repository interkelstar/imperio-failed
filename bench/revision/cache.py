"""Compare E4B prefix reuse under three llama.cpp cache configurations.

Replay the frozen revisions, cross the 512-token Gemma sliding window once,
then replay two earlier short inputs. Synthetic text only, no UI or effects.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter as clock
from unittest.mock import patch

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'engine'))
from revisions import BenchEngine, FIXED, GRAMMAR, REVISIONS, TOOLS


MODES = {'base': (), 'no-checkpoints': ('--ctx-checkpoints', '0'), 'full-swa': ('--swa-full',)}
PREFIX = '["'
RETURN = (3, 5)


def load(backend, mode):
    popen = subprocess.Popen

    def launch(args, **kw):
        if '--model' in args:
            args = [arg for arg in args if arg != '--swa-full'] + list(MODES[mode])
        return popen(args, **kw)

    with patch.object(subprocess, 'Popen', launch):
        return BenchEngine(backend, 'e4')


def prompts(engine):
    def tokens(text):
        return engine._post('POST', '/tokenize', dict(
            content=engine._head+text, add_special=True, parse_special=True))['tokens']

    # Stress KV eviction with one synthetic continuation. The installed model
    # has a 512-token SWA and the server's default microbatch is 512.
    tail = ' я ещё размышляю о том как это лучше объяснить'
    size = len(tokens(tail*10))-len(tokens(''))
    long = REVISIONS[-1]+tail*(1+11520//size)+' нет я передумал вернись к началу страницы'
    cases = [('short', i, q) for i, q in enumerate(REVISIONS)]
    cases += [('long', len(REVISIONS)-1, long)]
    cases += [('return', i, REVISIONS[i]) for i in RETURN]
    previous = tokens(FIXED)
    for kind, i, words in cases:
        prompt = FIXED+words+'"'
        ids = tokens(prompt+engine._tail+PREFIX)
        common = next((k for k, (a, b) in enumerate(zip(previous, ids)) if a != b),
                      min(len(previous), len(ids)))
        if kind == 'long' and not 1024 <= len(ids)-common < 3000:
            raise RuntimeError('Unexpected synthetic continuation length')
        yield kind, i, prompt, len(ids), common
        previous = ids


def measure(engine, prompt):
    start = clock()
    stream = ''
    first = None

    def observe(chunk):
        nonlocal stream, first
        if first is not None:
            return
        stream += chunk
        partial = stream.removeprefix(PREFIX).split('"', 1)[0]
        if sum(name.startswith(partial) for name in TOOLS.split()) == 1:
            first = round(1000*(clock()-start))

    text = engine.ask(prompt, 64, grammar=GRAMMAR, prefix=PREFIX, on_token=observe)
    ops = json.loads(text)
    if first is None or not 1 <= len(ops) <= 8 or any(op not in TOOLS.split() for op in ops):
        raise RuntimeError('Invalid proposal')
    return dict(ops=ops, ttft=engine.ttft_ms, first_ms=first, ms=engine.ms,
                **{k: engine.usage[k] for k in ('cache_n', 'prompt_n', 'prompt_ms')})


def run(mode, backend):
    def emit(**row):
        print(json.dumps(dict(mode=mode, **row)), flush=True)

    start = clock()
    with load(backend, mode) as engine:
        load_ms = round(1000*(clock()-start))
        cases = list(prompts(engine))  # Keep tokenizer requests out of the replay.
        proc = psutil.Process(engine.proc.pid)
        start = clock()
        engine.prime(FIXED)
        emit(kind='ready', backend=engine.backend, load_ms=load_ms,
             prime_ms=round(1000*(clock()-start)))
        short = []
        for kind, i, prompt, length, common in cases:
            result = measure(engine, prompt)
            # Tokenization defaults can change. Never report a computed cache
            # deficit if the independent token count disagrees with the server.
            counts_match = result['prompt_n']+result['cache_n'] == length
            result.update(kind=kind, index=i, common_n=common, input_n=length,
                          lost_n=max(0, common-result['cache_n']) if counts_match else None)
            if kind == 'short':
                short.append(result)
            elif kind == 'return':
                prior = short[i]
                result.update(same_ops=result['ops'] == prior['ops'],
                              delta_ms=result['ms']-prior['ms'],
                              delta_ttft=result['ttft']-prior['ttft'])
            emit(**result)
        summary = {k: median(r[k] for r in short)
                   for k in ('cache_n', 'prompt_n', 'prompt_ms', 'first_ms', 'ttft', 'ms')}
        emit(kind='median_short', **summary, peak_rss_mib=proc.memory_info().peak_wset//1048576)
        engine.forget()
        return [r['ops'] for r in short]


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--modes', nargs='+', choices=MODES, default=list(MODES))
    parser.add_argument('--backend', choices=('vulkan', 'cpu'), default='vulkan')
    args = parser.parse_args()
    results = {mode: run(mode, args.backend) for mode in args.modes}
    if 'base' in results:
        for mode, plans in results.items():
            if mode != 'base':
                changed = [i for i, (x, y) in enumerate(zip(results['base'], plans)) if x != y]
                print(json.dumps(dict(mode=mode, changed_short_plans=changed)), flush=True)
