"""Development-only PCM trial using the latest revision schedule, no stale tools."""
import argparse
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

import desk_session

root = Path(__file__).resolve().parents[2]
assert Path(desk_session.__file__).resolve().parent == root/'src'
original = desk_session.Session._infer
plan = desk_session.plan


def infer(session):
    def fresh(engine, words, history, valid, partial, **kw):
        key = session.speech.key
        if session.speech.words != words:
            raise InterruptedError
        def current():
            return valid() and session.speech.key == key
        def observe(orders):
            if not current():
                raise InterruptedError
            return partial(orders)
        return plan(engine, words, history, current, observe, **kw)

    # The controllers below are serial and do not replace an active gesture.
    # This change only withdraws work, never grants a stale result authority.
    with patch.object(desk_session, 'plan', fresh):
        return original(session)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('suite',choices=('short','long'))
    args = p.parse_args()
    with patch.object(desk_session.Session, '_infer', infer):
        if args.suite=='short':
            sys.path.insert(0,str(root/'bench/continuous'))
            import check
            raise SystemExit(0 if check.run(check.ROOT,260158,[]) else 1)
        script = root/'.local/dev-flow/score.py'
        sys.argv = [str(script),'--trial']
        runpy.run_path(str(script),run_name='__main__')
