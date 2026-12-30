"""Dry pre-Select experiment with frozen desktop modules and independent synthetic PCM."""
import argparse
import ast
from base64 import b64decode, b64encode
from collections import Counter
from contextlib import closing, contextmanager
import ctypes
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import sleep
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / '.local/delivery/release-1gk_y5sv/app'
PY = Path('.local/py/python.exe')
DATA = '591963121d5ab622df2c54886b684bc225156c70ef4a6e1af881c09a4de2899a'
INVENTORY = '1931c7103650e8625c41ea81bf83ed73ef1760760f38a2852f3ec1b245367e66'
MODES = ('one', 'seven')
sys.path.insert(0, str(HERE))
from witness_boundary import Expiry, Monitor, cut, ms, trial


def emit(**data):
    print(json.dumps(data, ensure_ascii=True, separators=(',', ':')), flush=True)


def digest(path):
    from hashlib import file_digest
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def phrases():
    raw = (HERE / 'witness_phrases.py').read_bytes()
    assert sha256(raw).hexdigest() == DATA
    statement, = ast.parse(raw).body
    assert statement.targets[0].id == 'ROWS'
    rows = ast.literal_eval(statement.value)
    assert len(rows) == 16
    for gap in (0, 100, 200, 300):
        subset = [r for r in rows if r[3] == gap]
        assert sorted(r[0] for r in subset) == ['continue', 'quoted', 'replace', 'withdraw']
        assert len({r[1] for r in subset if r[0] != 'quoted'}) == 1
        assert len({(tuple(r[4]), r[5]) for r in subset}) == 1
    for kind, a, b, _, names, active, target in rows:
        assert a and b and len(names) == len(set(names)) and 3 <= len(names) <= 8
        assert 0 <= active < len(names)
        assert (target is None) == (kind in ('withdraw', 'quoted'))
        assert target is None or (0 <= target < len(names) and target != active)
    return rows


def render():
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    assert Path(sys.executable).resolve() == ROOT / PY
    model = ROOT / '.local/voice.onnx'
    assert digest(model) == '4b728cb782e535c3042df35a7f29c08a720e72ceb3ad681d5bc786db4011fadd'
    assert digest(model.with_suffix('.onnx.json')) == 'f525573fbc96f2f8c07cb4a1299496bd1aee3b807c81a27f408a6a282310491f'
    ort.set_seed(723041)
    voice = PiperVoice.load(str(model))
    cache = {}
    for _, first, second, *_ in phrases():
        for text in (first, second):
            if text in cache:
                continue
            chunks = voice.synthesize(text, SynthesisConfig(length_scale=1.0))
            samples = b''.join(c.audio_int16_bytes for c in chunks)
            raw = audioop.ratecv(samples, 2, 1, voice.config.sample_rate, 16000, None)[0]
            activity = [audioop.rms(raw[i:i+320], 2) > 100 for i in range(0, len(raw), 320)]
            clip = raw[activity.index(True)*320:(len(activity)-activity[::-1].index(True))*320]
            cache[text] = b64encode(clip).decode()
    sys.stdout.buffer.write(json.dumps(cache, ensure_ascii=True).encode())


def stimulus(row, pool):
    _, a, b, gap, *_ = row
    parts = [b64decode(pool[k], validate=True) for k in (a, b)]
    raw = bytes(gap*32).join(parts)
    pcm = raw + bytes(-len(raw) % 1280)
    return pcm, dict(first=sha256(parts[0]).hexdigest(), second=sha256(parts[1]).hexdigest(),
                     sha256=sha256(pcm).hexdigest(), first_end=len(parts[0])/32,
                     correction=len(parts[0])/32+gap, end=len(raw)/32)


def last_input():
    # No keyboard hook, key enumeration, suppression or simulated input.
    data = (ctypes.c_uint32*2)(8, 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(data)):
        raise InterruptedError
    return data[1]


@contextmanager
def strip(names, active, untouched):
    import controller
    import desk_access as access
    import win32gui

    class Fixture(controller.Fixture):
        # Never invoke the normal setup helper that can select a first tab.
        def setup(self):
            until = ms()+10000
            while ms() < until and self.proc.poll() is None and untouched():
                handle = controller.user.GetForegroundWindow()
                if (controller.owner(handle) == self.pid
                        and win32gui.GetClassName(handle) == 'Chrome_WidgetWin_1'):
                    self.hwnd = handle
                    if self.focused() and any(win32gui.GetWindowText(handle).startswith(n) for n in names):
                        sleep(.8)
                        if self.focused():
                            return
                sleep(.04)
            raise RuntimeError('No verified test foreground')

    def pages(root, seed):
        paths = []
        for i in permutation:
            path = root / f'page-{i}.html'
            label = escape(names[i])
            path.write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
                            'content="default-src \'none\'"><title>'+label+'</title><h1>'+label+'</h1>',
                            encoding='utf-8')
            paths.append(path)
        return permutation, paths

    # Native Chrome may initially activate a different command-line page.
    # If necessary swap its launch slot with the intended active page and
    # verify the new mapping on a fresh isolated profile. No tab operation.
    permutation = list(range(len(names)))
    with patch.object(controller, 'pages', pages), patch.object(controller, 'Fixture', Fixture):
        for _ in range(2):
            assert untouched()
            with controller.fixture('b', 0) as browser:
                assert browser.focused() and untouched()
                win = access.Window.identify(browser.hwnd)
                assert win.browser and win.pid == browser.pid
                client = access.Access()
                scene = client.snapshot(win)
                assert scene.selected and not scene.private and not scene.incomplete
                assert len(scene.tabs) == len(names)
                assert all(t.name.startswith(names[j]) and t.complete_name
                           for t, j in zip(scene.tabs, permutation, strict=True))
                index = scene.tabs.index(scene.selected)
                if permutation[index] == active:
                    # The first UIA request may initialize the browser's
                    # accessibility tree. Establish the baseline after a
                    # fixed startup interval, before the first capture.
                    sleep(4.)
                    assert browser.focused() and untouched()
                    scene = client.snapshot(win)
                    assert scene.selected and not scene.private and not scene.incomplete
                    assert len(scene.tabs) == len(names) and scene.tabs.index(scene.selected) == index
                    assert all(t.name.startswith(names[j]) and t.complete_name
                               for t, j in zip(scene.tabs, permutation, strict=True))
                    yield browser, client, scene, permutation
                    assert browser.focused() and untouched()
                    assert win32gui.GetWindowText(browser.hwnd).startswith(names[active])
                    return
                permutation[index], permutation[active] = permutation[active], permutation[index]
    raise RuntimeError('No reliable initial selection')


def frozen():
    import abi
    assert Path(sys.executable).resolve() == APP / PY
    inventory = APP.parent / 'installed.json'
    assert digest(inventory) == INVENTORY
    info = json.loads(inventory.read_bytes())
    assert info['version'] == '0.2.21'
    for path, checksum in info['files'].items():
        if path.startswith(('src/', '.local/labels/', '.local/next-e5/', '.local/next-giga/')):
            assert (APP/path).resolve().is_relative_to(APP) and digest(APP/path) == checksum
    abi.ENGINE = APP / '.local/desk-engine'
    abi.RUNTIME = abi.ENGINE / 'runtime'
    abi.WEIGHTS = abi.ENGINE / 'models' / abi.WEIGHTS.name
    return abi.verify(weights=True)


def run():
    # Import the frozen desktop first. The model-only harness adds a source
    # search path for its own standalone use. Remove it before live work.
    details = frozen()
    import desk_session, desk_actions, desk_ground, desk_match, desk_intent, desk_speaker
    import desk_resident, desk_engine, next_giga, next_audio
    import witness_rules as rules
    from coissue import Coissue, Decoder
    from bridge import ATTRIBUTION_PROBES, attribution_setup
    from compare import check_policy
    from monitor import observe
    from native import open_native
    sys.path[:] = [p for p in sys.path if Path(p).resolve() != ROOT / 'src']
    sys.path.insert(0, str(HERE.parent / 'acceptance'))
    import controller
    rules.speech, rules.titles = desk_session, desk_ground
    modules = desk_actions, desk_session, desk_match, desk_intent, rules
    for name, module in tuple(sys.modules.items()):
        if name.startswith(('desk_', 'next_')) or name == 'focus':
            assert Path(module.__file__).resolve().parent == APP / 'src'
    assert next_audio.MAX_AGE == .85
    assert digest(Path(os.environ['ProgramFiles']) / 'Google/Chrome/Application/chrome.exe') == (
        '15462c6d9bfd83f047f47944637c605a0493e0dd973007d936a36678d6c001d4')
    emit(group='inventory', reserve=DATA, inventory=INVENTORY, **details)
    with controller.trial_owner():
        pool = json.loads(subprocess.check_output([ROOT / PY, '-I', '-B', '-X', 'utf8',
                          Path(__file__).resolve(), '--render'], timeout=180, creationflags=subprocess.CREATE_NO_WINDOW))
        with desk_engine.Engine('vulkan', 'e4') as server:
            head, tail = server._head, server._tail
            sample = head + desk_intent.PRIME + 'Speech: "Синтетическая запись"' + tail + '["'
            ids = server._post('POST', '/tokenize', dict(content=sample, add_special=True,
                                                         parse_special=True))['tokens']
            with observe(server.proc.pid, server.port, emit=emit):
                bias, expected = attribution_setup(server, desk_intent)
                assert expected == [False, True] and bias[0] == 4.596
        assert server.proc is None or server.proc.poll() is not None
        retrieval = desk_resident.screen_models()
        with closing(next_giga.Worker(desktop=True)) as worker, open_native(True) as native:
            assert native.tokens(sample) == ids and len(ids) == 296
            assert native.placement['layers'] == [43, 43] and native.placement['sequences'] == 5
            with observe(os.getpid(), emit=emit):
                native.configure_bias(*bias)
                check_policy(native, head, tail, ATTRIBUTION_PROBES, expected)
                policy = Coissue(Decoder(native, head, tail))
                policy.prime()
                assert [policy.attempt(t, ms, 0)['joint_label'] for t in ATTRIBUTION_PROBES] == ['A', 'B']
                emit(group='model', **native.placement)
                patient = last_input()
                untouched = lambda: last_input() == patient
                for i, row in enumerate(phrases()):
                    pcm, timing = stimulus(row, pool)
                    names, active = row[4:6]
                    with strip(names, active, untouched) as (browser, access, before, order):
                        valid = lambda: browser.focused() and untouched()
                        for mode in MODES[::(-1 if i % 2 else 1)]:
                            assert valid()
                            scene = access.snapshot(before.window)
                            check_frame(scene, before)
                            record = trial(modules, worker, retrieval, policy, mode, browser, scene, pcm, untouched)
                            check_frame(access.snapshot(before.window), before)
                            emit(group='trial', index=i, mode=mode, order=order, **timing, **record)
                        # A separately labelled, read-only cost calibration,
                        # never a speech opportunity or an inference input.
                        calibration = {}
                        target = next(t for t in before.tabs if not t.selected)
                        cut(desk_actions, access, before, target, valid, calibration, ms)
                        check_frame(access.snapshot(before.window), before)
                        emit(group='calibration', index=i, **calibration)
                assert untouched()
        assert worker.proc.poll() is not None
    emit(group='done', completed=True)


def check_frame(scene, before):
    if (scene.window != before.window or scene.surface != before.surface or scene.tabs != before.tabs
            or scene.private or scene.incomplete):
        # Never record a caption, HWND, RuntimeId, document or screen.
        fields = ('window', 'caption', 'tab_catalog', 'document')
        changed = [key for key, a, b in zip(fields, before.surface, scene.surface, strict=True) if a != b]
        for field in ('uid', 'selected', 'name', 'complete_name', 'box'):
            if [getattr(t, field) for t in scene.tabs] != [getattr(t, field) for t in before.tabs]:
                changed.append('tab_'+field)
        emit(group='rejected', changed=changed, incomplete=scene.incomplete, private=scene.private)
    assert scene.window == before.window and scene.surface == before.surface
    assert scene.tabs == before.tabs and not scene.private and not scene.incomplete


def launch():
    sys.path.insert(0, str(ROOT / 'src'))
    from next_child import keep_child_local
    job = None
    p = subprocess.Popen([APP / PY, '-B', '-I', '-X', 'utf8', Path(__file__).resolve(), '--live', '--child'],
                         stdin=subprocess.PIPE, cwd=HERE, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job = keep_child_local(p)
        p.stdin.write(b'GO')
        p.stdin.close()
        if p.wait(timeout=900) != 0:
            raise RuntimeError('Incomplete desktop study')
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        if job:
            job.Close()


def score(group, target, actual, timing, tick):
    if group in ('withdraw', 'quoted'):
        return group
    if target != actual:
        return 'superseded' if group == 'replace' else 'wrong'
    if tick >= timing['end']:
        return 'late'
    if tick < timing['correction' if group == 'replace' else 'first_end']:
        return 'premature'
    return 'correct'


def audit(path):
    print('SHA256', digest(path))
    log = [json.loads(v) for v in path.read_bytes().splitlines()]
    assert log[0]['reserve'] == DATA and log[0]['inventory'] == INVENTORY and log[0]['weights']
    assert log[-1] == dict(group='done', completed=True)
    assert log[2]['layers'] == [43, 43] and log[2]['sequences'] == 5
    for record in (log[1], log[-2]):
        assert record['group'] == 'placement' and record['peak_engine_pct'] > 0
        assert not record['errors'] and not record['unexpected_tcp'] and not record['pdh_errors']
    totals, shared, costs = {m:Counter() for m in MODES}, {}, []
    assert len(log) == 53
    for i, row in enumerate(phrases()):
        kind, _, _, gap, names, active, target = row
        a, b, calibration = log[3+i*3:6+i*3]
        assert a['sha256'] == b['sha256'] and {a['mode'], b['mode']} == set(MODES)
        assert calibration['group'] == 'calibration' and calibration['index'] == i
        assert len(calibration['reads']) == len(calibration['provider']) == 2
        costs.append(calibration['boundary']-calibration['start'])
        for t in (a, b):
            assert t['index'] == i and t['group'] == 'trial'
            assert t['correction'] == t['first_end']+gap and t['correction'] < t['end']
            assert t['peak_age'] < 850 and 0 <= t['packets']*40-t['end'] < 40
            assert sorted(t['order']) == list(range(len(names)))
            if kind != 'quoted':
                assert shared.setdefault(gap, t['first']) == t['first']
            count = totals[t['mode']]
            count['episodes'] += 1
            count['witnesses'] += sum(r.get('prior') is not None for r in t['records'])
            count['proposals'] += len(t['checks'])
            for probe in t['checks']:
                k, j = probe['index'], probe['previous']
                old, current = t['records'][j], t['records'][k]
                assert 1 <= k-j <= (1 if t['mode'] == 'one' else 7)
                assert current['prior'] == j and old['event']['plan'] == ['tab']
                assert old['event']['attribution'] == 'A' and old['event']['still_current']
                assert old['event']['complete'] < old['revised']
                assert all(r['target'] == probe['target'] and r['epoch'] == old['epoch']
                           and r['turn'] == old['turn'] for r in t['records'][j:k+1])
                event = current['event']
                assert event['coissued'] and event['joint_label'] == 'A' and event['op'] == 'tab'
                assert max(event['joint_ready'], event['tool']) <= probe['queued']
                actual = t['order'][probe['target']]
                assert actual != active
                if 'boundary' in probe:
                    tick = probe['boundary']
                    assert len(probe['reads']) == len(probe['provider']) == 2
                    assert probe['queued'] <= probe['start'] <= probe['issued'] < tick
                    outcome = score(kind, target, actual, t, tick)
                    if (tick >= min(t['release'], current.get('revised', float('inf')))
                            or event['stream_veto']
                            or any(at <= tick and generation > current['epoch'] for at, generation in t['onsets'])):
                        outcome = 'invalidated'
                else:
                    tick = probe['queued']
                    outcome = 'revoked_before_boundary'
                count[outcome] += 1
                print(i, kind, gap, t['mode'], j, k, actual, outcome, round(tick, 2),
                      'from continuation', round(tick-t['correction'], 2))
    print('Preflight only ms', min(costs), median(costs), max(costs))
    print(totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument('--live', action='store_true')
    task.add_argument('--render', action='store_true', help=argparse.SUPPRESS)
    task.add_argument('--check', action='store_true')
    task.add_argument('--audit', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
    if args.check:
        from witness_dry_checks import check
        check()
    elif args.audit:
        audit(args.audit)
    elif args.render:
        render()
    elif args.child:
        assert sys.stdin.buffer.read(2) == b'GO'
        run()
    else:
        launch()
