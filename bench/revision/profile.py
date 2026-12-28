"""Instrument the speech proposal pipeline for timing only. Use synthetic fixtures."""
from pathlib import Path
import sys
from time import monotonic as clock
from functools import partial
from unittest.mock import patch
from argparse import ArgumentParser
from contextlib import ExitStack
import subprocess

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'continuous'))
import check
import desk_session
import desk_engine

project = desk_session.plan
publish = desk_session.Session._publish
start = clock()


def stamp(*args):
    print(round((clock()-start)*1000), *args, flush=True)


def observed(self, *args, **kwargs):
    global start
    old = self.speech
    publish(self, *args, **kwargs)
    if self.speech != old:
        if not old.words:
            start = clock()
        stamp('speech', self.speech.revision, self.speech.formed, round(1000*(clock()-self.last_voice)),
              'end' if self.speech.sealed else '',self.speech.words)


def timed(engine, words, history, valid, partial, **kw):
    before = clock()
    def report(orders):
        stamp('proposal',round(1000*(clock()-before)),*orders)
        partial(orders)
    stamp('start',words)
    try:
        result = project(engine, words, history, valid, report, **kw)
        stamp('complete',engine.ttft_ms,engine.ms,engine.usage.get('prompt_n'),*result)
        return result
    except InterruptedError:
        stamp('interrupted',round(1000*(clock()-before)))
        raise


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--cpu', action='store_true')
    p.add_argument('--quiet', action='store_true')
    p.add_argument('--no-gpu-menu', action='store_true')
    p.add_argument('--first-token', choices=('tabs', 'moves', 'absolute', 'direction'))
    group = p.add_mutually_exclusive_group()
    group.add_argument('--swa-full', action='store_true')
    group.add_argument('--no-checkpoints', action='store_true')
    group.add_argument('--baseline', action='store_true')
    p.add_argument('--seed', type=int, default=25319)
    p.add_argument('cases', nargs='*')
    args = p.parse_args()
    device = 'cpu' if args.cpu else 'auto'
    popen = subprocess.Popen

    def launch(argv, *a, **k):
        if isinstance(argv, (list, tuple)) and '--model' in argv and Path(argv[0]).name == 'llama-server.exe':
            if args.baseline or args.no_checkpoints:
                argv = [arg for arg in argv if arg != '--swa-full']
            if args.swa_full and '--swa-full' not in argv:
                argv = [*argv, '--swa-full']
            if args.no_checkpoints:
                argv = [*argv, '--ctx-checkpoints', '0']
        return popen(argv, *a, **k)

    print('Synthetic timing configuration', vars(args), flush=True)
    with ExitStack() as stack:
        if args.first_token:
            sys.path.insert(0, str(Path(__file__).parent))
            import distinct
            import desk_intent
            names = distinct.RENAME.copy()
            if args.first_token == 'tabs':
                names = {k:v for k,v in names.items() if k in ('next','previous','first','last')}
            elif args.first_token != 'moves':
                from edges import MODES
                names = MODES[args.first_token]
            with patch.object(distinct, 'RENAME', names):
                settings = distinct.alternative()
            stack.enter_context(patch.multiple(desk_intent, **settings))
        if not args.quiet:
            stack.enter_context(patch.object(desk_session.Session, '_publish', observed))
            stack.enter_context(patch.object(desk_session, 'plan', timed))
        stack.enter_context(patch.object(subprocess, 'Popen', launch))
        if args.no_gpu_menu:
            stack.enter_context(patch.object(desk_engine.Engine, 'prepare', lambda *a, **k: False))
        stack.enter_context(patch.object(desk_engine, 'Engine', partial(desk_engine.Engine, backend=device)))
        passed = check.run(check.ROOT, args.seed, args.cases)
        raise SystemExit(0 if passed else 1)
