"""UIA-only dwell probe for the independent observer, with no Host or model."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
try:
    import run as controller
finally:
    sys.path.pop(0)


def main(args):
    verified = controller.require
    verified(sys.flags.isolated and sys.dont_write_bytecode and len(args) == 3
             and Path(sys.executable).resolve() == controller.PYTHON, 'Use the installed interpreter')
    controller.verified_seal(args[2])
    identity = controller.package(Path(args[0]), args[1], full=False)
    h, suite, (Browser, _) = controller.load()
    file = HERE/'evidence/interrupted/dwell.json'
    verified(not file.exists(), 'Refusing to overwrite receipts')
    observations = []
    with h.c.trial_owner(), tempfile.TemporaryDirectory(dir=controller.LOCAL) as folder, ExitStack() as context:
        key = suite.CASES[0].key
        emit, checksums = controller.generated(h, suite, key)
        context.enter_context(patch.object(h, 'pages', emit))
        target = Browser(Path(folder), 'Chrome', suite.seed(key), suite.fixture(key)['site'], suite.FACT_KEY[key])
        context.callback(target.close)
        start = time.monotonic()
        while target.focused() and time.monotonic()-start < 8:
            samples = Counter()

            def trace(frame, event, result):
                if frame.f_code.co_filename != str(HERE/'measure.py') or frame.f_code.co_name != 'read':
                    return
                if event == 'return':
                    samples['line '+str(frame.f_lineno)] += 1
                    if frame.f_lineno == 101:
                        local = frame.f_locals
                        tab, label = local['tab'], local['label']
                        samples['index '+str(target.order.index(tab))] += 1
                        samples['label offset '+str(label.find(h.labels[tab][0]))] += 1
                if event == 'exception':
                    samples['exception '+result[0].__name__+' line '+str(frame.f_lineno)] += 1
                return trace

            sys.settrace(trace)
            try:
                state = target.observe()
            except RuntimeError:
                state = None
            finally:
                sys.settrace(None)
            observations.append(dict(ms=round(1000*(time.monotonic()-start)), ok=bool(state),
                                     available=bool(state and state['fact']), branches=dict(samples)))
            time.sleep(.45)
    controller.write(file, dict(identity=identity, html=checksums, observations=observations))
    for row in observations:
        print(row)


if __name__ == '__main__':
    main(sys.argv[1:])
