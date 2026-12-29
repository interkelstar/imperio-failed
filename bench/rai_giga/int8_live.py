"""Paired INT8 CPU ablations. The isolated owner only handles synthetic data."""
from base64 import b64decode
from collections import Counter
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter_ns as clock
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import int8_cache
# Estuary's original acoustic renderer imports its own run.py by name.
spec = importlib.util.spec_from_file_location('cpu_study', HERE/'run.py')
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
LOCAL, ROOT, digest, profile_cpu = run.LOCAL, run.ROOT, run.digest, run.profile_cpu


PINS = {
    HERE/'run.py': 'a50ac9e2f806c096038710e5da82a5591b5bdb902fd7561eaa9df53ffe84d457',
    HERE/'middle.py': '1798c6d42d88637e20ec8c1778aafdb1a0acdf9c8752cf94a627c98b990439ea',
    HERE/'profile_cpu.py': 'd7788349d64dd3700da9dfe73a42593a58f647bef4cb30ec733557c01ee7eb58',
}
ORDERS = ('AGPB', 'BPGA')
CLIPS, LIVE, CHUNKS = 24, 403, 451
FIRST = ('first_text', 'first_lexical', 'first_formed')


class Latency(profile_cpu.Study):
    """Mark the feed call that supplied the first text and progress markers."""
    def monitor(self, bank, order):
        import next_giga as g
        method = g.DesktopDecoder.markers
        seen = set()

        def watch(decoder, final=False):
            lexical, complete = method(decoder, final)
            row = self.rows[-1]
            if row['phase'] == 'live':
                for key, present in zip(FIRST, (decoder.text.strip(), lexical, complete), strict=True):
                    pair = row['case'], key
                    if present and pair not in seen:
                        assert 'middle_ns' in row
                        row[key] = True
                        seen.add(pair)
            return lexical, complete

        with patch.object(g.DesktopDecoder, 'markers', watch):
            records, report = super().monitor(bank, order)
        assert report['summary']['active']['call']['n'] == LIVE
        assert sum('middle_ns' in row for row in self.rows) == CHUNKS
        for key in FIRST:
            report['summary'][key] = profile_cpu.describe([r['call_ns'] for r in self.rows if key in r])
        return records, report


def audit(model, study, bank, mode):
    """Separate traversal. Hash the raw ordered tensor bytes, never save activations."""
    import torch
    encoder = model.encoder
    chunk, layer = encoder._forward_chunk, encoder._stream_layer
    geometry = encoder._stream_geometry
    counts = Counter()
    hashes = {}

    def tensor(name, t):
        assert isinstance(t, torch.Tensor) and t.device.type == 'cpu' and t.numel()
        data = t.detach().contiguous().numpy()
        tag = f'{name}:{data.dtype.str}:{data.shape}:{data.nbytes}\n'.encode('ascii')
        h = hashes.setdefault(name, sha256())
        h.update(tag)
        h.update(memoryview(data).cast('B'))
        counts[name] += 1

    def block(x, lengths, state, lang_embedding=None):
        result = chunk(x, lengths, state, lang_embedding)
        tensor('encoded', result)
        values = state.tensors()
        assert len(values) == 54
        for t in values:
            tensor('state', t)
        return result

    def transform(*args, **kwargs):
        result = layer(*args, **kwargs)
        tensor('layer', result)
        return result

    def grid(*args, **kwargs):
        counts['geometry'] += 1
        return geometry(*args, **kwargs)

    def rescore(module, args, outputs):
        encoded, sizes = outputs
        tensor('rescore', encoded)
        tensor('lengths', sizes)

    def projection(module, args, output):
        tensor('projection', output)

    with ExitStack() as context:
        context.enter_context(patch.object(encoder, '_forward_chunk', block))
        context.enter_context(patch.object(encoder, '_stream_layer', transform))
        context.enter_context(patch.object(encoder, '_stream_geometry', grid))
        context.enter_context(model.register_forward_hook(rescore))
        for stack in encoder.encoder.encoders:
            context.enter_context(stack.proj.register_forward_hook(projection))
        rows = {k: study.transcribe(model, pcm) for k, pcm in bank.items()}

    assert counts == dict(encoded=CHUNKS, state=54*CHUNKS, layer=19*CHUNKS,
                          geometry=(2 if mode in 'GB' else 19)*CHUNKS,
                          projection=6*(CHUNKS+CLIPS), rescore=CLIPS, lengths=CLIPS), counts
    return rows, dict(counts=dict(counts), bits={k: h.hexdigest() for k,h in hashes.items()})


def child(study, ref, mode, block):
    out = Path.cwd()
    assert mode in tuple(ORDERS[0]) and block in ('0', '1')
    assert out.resolve() == out and out.parent == LOCAL and out.name.startswith('giga-load-')
    assert all(Path(path).resolve().is_relative_to(ROOT) for path in sys.path)
    assert all(Path(os.environ[k]) == out for k in ('USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP'))
    assert os.environ['OPENBLAS_NUM_THREADS'] == '1'
    job = ct.c_int()
    assert sys.stdin.buffer.read(3) == b'GO\n' and ct.windll.kernel32.IsProcessInJob(
        ct.c_void_p(-1), None, ct.byref(job)) and job.value
    raw = sys.stdin.buffer.read(12*study.MIB)
    assert len(raw) < 12*study.MIB
    study.check(full=True)
    bank = {k:b64decode(v, validate=True) for k,v in json.loads(raw).items()}
    del raw
    assert list(bank) == list(ref) and len(bank) == CLIPS
    assert all(sha256(data).hexdigest() == ref[k]['planned_pcm'] for k,data in bank.items())
    import next_giga as g
    import psutil
    assert Path(g.__file__).resolve() == ROOT/'src/next_giga.py' and g.ASSETS == study.LAB
    assert g.SOURCE == digest(study.LAB/'modeling_gigaam.py')
    proc = psutil.Process()
    marks, started = {}, clock()

    def mark(name):
        elapsed = clock() - started
        m = proc.memory_info()
        marks[name] = dict(elapsed_ns=elapsed, private=m.private, peak=m.peak_pagefile,
                           rss=m.rss, peak_rss=m.peak_wset)

    mark('initial')
    model = g.load(desktop=True)
    mark('loaded')
    assert Path(sys.modules['modeling_gigaam'].__file__).resolve() == study.LAB/'modeling_gigaam.py'
    with int8_cache.applied(model, mode):
        mark('configured')
        warm = g.DesktopDecoder(model)
        for _ in range(12):
            warm.feed(bytes(1280))
        warm.finish()
        del warm
        mark('ready')
        order = list(bank) if block == '0' else list(reversed(bank))
        rows, measurements = Latency(model, False).monitor(bank, order)
        mark('timed')
        evidence = [rows]
        check = None
        if block == '0':
            control, check = audit(model, study, bank, mode)
            evidence.append(control)
            mark('audit')
        state = study.fingerprint(model)
        mark('fingerprint')
    assert all(Path(path).resolve().is_relative_to(ROOT) for path in sys.path)
    print(json.dumps(dict(mode=mode, block=int(block), rows=evidence, state=state,
                          measurements=measurements, marks=marks, audit=check), allow_nan=False))


def delta(left, right):
    assert len(left) == len(right)
    if not left:
        return None
    differences = [a-b for a,b in zip(left, right)]
    return dict(n=len(left), faster=sum(v>0 for v in differences),
                median_ms=round(median(differences)/1e6, 5),
                total_ms=round(sum(differences)/1e6, 5))


def paired(before, after):
    a, b = before['measurements'], after['measurements']
    left, right = a['samples'], b['samples']
    # Identity here includes the first-text flags, original position, phase,
    # case and valid length. Only measured durations can differ.
    def shape(rows):
        return [{k:v for k,v in r.items() if not k.endswith('_ns')} for r in rows]
    assert shape(left) == shape(right)

    def group(predicate, key='call_ns'):
        return delta(*[[r[key] for r in rows if predicate(r)] for rows in (left,right)])

    def live(r):
        return r['phase'] == 'live' and 'middle_ns' in r

    result = {k:group(live, k+'_ns') for k in ('call','middle','chunk')}
    for k in FIRST:
        result[k] = group(lambda r: k in r)
    for k in ('padding','finish','rescore'):
        result[k] = group(lambda r: r['phase'] == k and (k == 'rescore' or 'middle_ns' in r))
    for k in ('wall','process'):
        result[k+'_ms'] = round((a[k+'_ns']-b[k+'_ns'])/1e6, 5)
    for k in ('ready','timed'):
        m, n = before['marks'][k], after['marks'][k]
        result[k+'_private_mib'] = round((m['private']-n['private'])/(1 << 20), 3)
    return result


def main(args):
    assert args in (['--check'], ['--live']) or (len(args)==3 and args[0]=='--child')
    for path, expected in PINS.items():
        assert digest(path) == expected
    assert Path(int8_cache.__file__).resolve() == HERE/'int8_cache.py'
    study, ref = run.setup()
    if args[0] == '--child':
        return child(study, ref, *args[1:])
    int8_cache.inert()
    assert ORDERS[1] == ORDERS[0][::-1] and set(ORDERS[0]) == set('AGPB')
    assert delta([8000000,3000000,7000000], [5000000,4000000,4000000]) == dict(
        n=3, faster=2, median_ms=3., total_ms=5.)
    if args == ['--check']:
        assert not {'numpy','torch','onnx','onnxruntime','next_giga','modeling_gigaam'} & sys.modules.keys()
        print('Pinned sources, synthetic receipts, geometry lifetime and paired sign verified')
        return

    from memory_edge import owner
    with owner():
        study.check(full=True)
        previous = LOCAL/'giga-load-tlidrm59/0-stock.json'
        assert digest(previous) == run.STOCK
        base = json.loads(previous.read_bytes())
        assert base['mode'] == 'stock' and list(base['rows'][0]) == list(ref)
        study.verify([base])
        sys.path.insert(0, str(study.ACOUSTIC))
        import recover
        assert Path(recover.controller.__file__).resolve() == study.ACOUSTIC.parent/'run.py'
        assert Path(recover.__file__).resolve() == study.ACOUSTIC/'recover.py'
        assert list(recover.verify_selection()[0]) == list(ref)
        out = Path(tempfile.mkdtemp(dir=LOCAL, prefix='giga-load-'))
        print(out, flush=True)
        pins = {k: digest(HERE/k) for k in ('int8_cache.py','int8_live.py')}
        bank, renders = study.clips(ref, out)
        files, results, comparisons = {}, {}, []
        for block, order in enumerate(ORDERS):
            data = {}
            for mode in order:
                label = f'{block}-{mode}'
                assert all(digest(HERE/k) == v for k,v in pins.items())
                with patch.object(study, '__file__', __file__):
                    raw, monitor = study.spawn(out, mode, args=[str(block)], bank=bank)
                case = json.loads(raw)
                assert (case['mode'], case['block']) == (mode, block)
                assert len(case['rows']) == 2-block
                assert all(list(row) == (list(ref) if not block else list(reversed(ref)))
                           and sum(len(v['packets']) for v in row.values()) == 1763 for row in case['rows'])
                study.verify([base, case])
                if block == 0:
                    check = case['audit']
                    assert check and (mode == 'A' or data['A']['audit']['bits'] == check['bits']), label
                else:
                    assert case['audit'] is None
                data[mode] = {k:case[k] for k in ('mode','block','measurements','marks','audit')}
                data[mode]['monitor'] = monitor
                name = label+'.json'
                run.save(out, name, data[mode])
                files[name] = digest(out/name)
                m = case['measurements']
                results[label] = dict(active=m['summary']['active'], first=m['summary']['first_text'],
                                      cpu_s=m['process_ns']/1e9, wall_s=m['wall_ns']/1e9,
                                      ready_mib=round(case['marks']['ready']['private']/study.MIB, 2),
                                      job_peak_mib=monitor['job_peak'])
                print(label, results[label], flush=True)
            comparisons.append({mode:paired(data['A'], data[mode]) for mode in 'GPB'})
            print('Paired baseline minus candidate', block, comparisons[-1], flush=True)
        assert all(digest(HERE/k) == v for k,v in pins.items())
        assert all(digest(out/k) == v for k,v in files.items())
        run.save(out, 'verified.json', dict(source=run.SOURCE, scripts=pins, reference=run.STOCK,
                 files=files, renders=renders, orders=ORDERS, results=results, paired=comparisons,
                 matched_packets_per_mode=3526, audited_chunks_per_mode=CHUNKS))


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode):
        raise SystemExit('Use the private development Python with -I -B')
    main(sys.argv[1:])
