"""Replay growing synthetic speech through the frozen ordered-action prompt."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import subprocess
from unittest.mock import patch
from statistics import median
from time import perf_counter as clock

sys.path.insert(0, str(Path(__file__).parent))
from compare import BenchEngine, LAB
from ordered import GRAMMAR, HEADER, TOOLS


FIXED = HEADER+'"'
REVISIONS = (
    'не мог бы ты',
    'не мог бы ты показать',
    'не мог бы ты показать самый низ',
    'не мог бы ты показать самый низ страницы',
    'не мог бы ты показать самый низ страницы хотя нет',
    'не мог бы ты показать самый низ страницы хотя нет лучше самый верх',
    'сверни',
    'сверни это окно',
    'сверни это окно и потом',
    'сверни это окно и потом запусти',
    'сверни это окно и потом запусти блокнот',
    'открой новую',
    'открой новую вкладку',
    'открой новую вкладку и сразу',
    'открой новую вкладку и сразу вернись назад',
    'вроде бы',
    'вроде бы пора немного',
    'вроде бы пора немного опуститься ниже',
)


def run(backend, name, mode, count):
    prefilled = mode.endswith(('prefix', 'first'))
    popen = subprocess.Popen

    def launch(args, **kwargs):
        if mode.startswith('ub'):
            args += ['-ub', mode[2]]
        if mode.startswith('threads'):
            args[args.index('--threads')+1] = '6'
            args[args.index('--threads-batch')+1] = '6'
        return popen(args, **kwargs)

    with patch.object(subprocess, 'Popen', launch):
        engine = BenchEngine(backend, name)
    rows = []
    try:
        start = clock()
        engine.prime(FIXED)
        print(backend, name, mode, 'prime', round(1000*(clock()-start)), flush=True)
        grammar = GRAMMAR
        prefix = ''
        if prefilled:
            prefix = '["'
            if mode.startswith('raw'):
                engine._tail = '\n'
            if mode.startswith('role'):
                engine._tail = '\nPlan: '
            if mode.startswith('closed'):
                engine._tail = '<|im_end|>\n'
        else:
            grammar = GRAMMAR.replace('root ::= op', r'root ::= "[\"" op')
        for i, words in enumerate(REVISIONS[:count]):
            times = []
            started = clock()

            def progress(chunk):
                times.append((round(1000*(clock()-started)), chunk))

            reply = engine.ask(FIXED+words+'"', limit=1 if mode.endswith('first') else 64,
                               grammar=grammar, on_token=progress, prefix=prefix)
            try:
                parts = json.loads(reply)
                complete = (isinstance(parts, list) and 1 <= len(parts) <= 8
                            and all(name in TOOLS.split() for name in parts))
            except ValueError:
                complete = False
            rows.append(dict(i=i, chunks=times, ms=engine.ms, ttft=engine.ttft_ms, complete=complete,
                             reply=reply, **engine.usage))
            print(i, engine.usage['prompt_n'], engine.ttft_ms, engine.ms, repr(reply), flush=True)
        engine.forget()
    finally:
        engine.close()
    path = LAB/f'{backend}-{name}-{mode}-revisions.json'
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    print(backend, name, mode, 'median TTFT', median(r['ttft'] for r in rows),
          'median total', median(r['ms'] for r in rows), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('pairs', nargs='+')
    parser.add_argument('--count', type=int, default=len(REVISIONS))
    args = parser.parse_args()
    for spec in args.pairs:
        run(*spec.split('/'), args.count)
