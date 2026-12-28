r"""Paired CPU experiment for GigaAM v4. No recording, saved weights or UI.

Run .local\py\python.exe -B -X utf8 bench\speech\quantized.py [--full] [--paced]
on Windows. Default: 8 fixed clips, projected 40 ms packet clock. --full uses all
16 clips. --paced waits for each packet's deadline and includes CPU spin while idle.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter as clock, process_time, sleep

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import PACKET, assess, offline, packets, stats, words
from next_giga import Decoder, load


MODES = (('fp32', 160), ('int8', 160), ('fp32', 320), ('int8', 320))
# Balance positions and pairwise carry-over across each block of four clips.
ORDERS = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def emit(event, **fields):
    print(json.dumps(dict(event=event, **fields), ensure_ascii=False), flush=True)


def stream(model, context, pcm, end, paced=False):
    # Keep the product decoder and one e2e head. A fresh stream is constructed
    # on the first packet, as in next_giga.serve. Reporting is outside timing.
    calls, waits, revisions = [], [], []
    available = 0.
    text = ''
    cpu = process_time()
    start = clock()
    for offset in range(0, len(pcm), PACKET):
        arrival = (offset+PACKET)/32
        if paced:
            delay = start+arrival/1000-clock()
            if delay > 0:
                sleep(delay)
        t = clock()
        if not offset:
            decoder = Decoder(model, context, punctuated=True)
        new = decoder.feed(pcm[offset:offset+PACKET])
        duration = (clock()-t)*1000
        begin = (t-start)*1000 if paced else max(arrival, available)
        waits.append(max(0., begin-arrival))
        available = begin+duration
        calls.append(duration)
        if text != new:
            revisions.append((available, new))
            text = new
    t = clock()
    text = decoder.finish()
    flush = (clock()-t)*1000
    return dict(cpu=(process_time()-cpu)*1000, compute=sum(calls)+flush,
                final=available+flush-end, flush=flush, calls=calls, waits=waits,
                revisions=revisions, text=text)


def quantize(model):
    import torch
    from torch.ao.nn.quantized.dynamic import Linear
    from torch.ao.quantization import quantize_dynamic
    base = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    layers = {k: m for k, m in base.named_modules() if type(m) is torch.nn.Linear}
    if not layers or any(m.weight.dtype != torch.float32 for m in layers.values()):
        raise RuntimeError('Expected FP32 Linear weights')
    t = clock()
    compact = quantize_dynamic(base, {torch.nn.Linear}, dtype=torch.qint8, inplace=False)
    packed = {k: m for k, m in compact.named_modules() if isinstance(m, Linear)}
    if layers.keys() != packed.keys() or any(m._packed_params.dtype != torch.qint8
                                             for m in packed.values()):
        raise RuntimeError('Incomplete Linear conversion')
    emit('converted', ms=round(1000*(clock()-t)), layers=len(layers),
         weights=sum(m.weight.numel() for m in layers.values()),
         total_parameters=sum(p.numel() for p in base.parameters()))
    variants = dict(fp32=base, int8=compact)
    # Check actual execution, then remove all instrumentation before timing.
    used = set()
    hooks = [m.register_forward_hook(lambda m, args, out: used.add(id(m)))
             for m in packed.values()]
    try:
        for precision, context in MODES:
            model.encoder, model.heads['e2e'] = variants[precision]
            stream(model, context, bytes(PACKET*12), 480)
    finally:
        for hook in hooks:
            hook.remove()
    if not used:
        raise RuntimeError('No quantized Linear called during warm-up')
    emit('warm', executed_layers=len(used))
    return variants


def first_complete(clip, first, end, revisions):
    expected = words(clip.first)
    for at, text in revisions:
        finished = words(text)
        if text and text[-1].isalnum():
            finished = finished[:-1]
        if at < end and finished[:len(expected)] == expected:
            return at-first
    return None


def summary(rows):
    audio_ms = sum(r['end'] for r in rows)
    for index, (precision, context) in enumerate(MODES):
        data = [r[index] for r in rows]
        def total(key):
            return sum(d[key] for d in data)

        calls = [round(v, 2) for d in data for v in d['calls']]
        waits = [round(v, 2) for d in data for v in d['waits']]
        early = [round(d['early'], 1) for d in data if d['early'] is not None]
        emit('result', precision=precision, context=context,
             clips=len(data), audio_ms=audio_ms, words=total('words'),
             word_errors=total('word_errors'), wer=round(100*total('word_errors')/total('words'), 2),
             exact=total('exact'), joins=total('boundary'), tails=total('tail'),
             changes_from_fp32=[r['key'] for r in rows
                                if words(r[index]['text']) != words(r[index-index%2]['text'])],
             compute_rtf=round(total('compute')/audio_ms, 3),
             cpu_seconds_per_audio_second=round(total('cpu')/audio_ms, 3),
             packets=len(calls), feed_ms=stats(calls), queue_ms=stats(waits),
             over_850=sum(v > 850 for d in data for v in d['waits']),
             flush_ms=stats([round(d['flush'], 1) for d in data]),
             final_ms=stats([round(d['final'], 1) for d in data]),
             early=len(early), first_clause_ms=stats(early))


def measure(full, paced):
    import psutil
    start = clock()
    # Synthesize the complete seeded set even for the short test so the same
    # inputs share a digest. Select two clips per group and two per gap.
    cases = [case for i, case in enumerate(packets()) if full or i%4 in (i//4, (i//4+1)%4)]
    digest = sha256(''.join(sha256(c[1]).hexdigest() for c in cases).encode('ascii')).hexdigest()
    emit('inputs', count=len(cases), ordered_hash_digest=digest, paced=paced)
    t = clock()
    model = load()
    import torch
    if str(model._device) != 'cpu':
        raise RuntimeError('CPU required')
    emit('loaded', ms=round(1000*(clock()-t)), torch=torch.__version__,
         threads=torch.get_num_threads(), engine=torch.backends.quantized.engine)
    variants = quantize(model)
    rows = []
    for idx, (clip, pcm, first, end) in enumerate(cases):
        row = dict(key=clip.key, end=end)
        for index in ORDERS[idx%4]:
            precision, context = MODES[index]
            model.encoder, model.heads['e2e'] = variants[precision]
            data = stream(model, context, pcm, end, paced)
            data['early'] = first_complete(clip, first, end, data.pop('revisions'))
            data.update(assess(clip, data['text']))
            row[index] = data
        rows.append(row)
        emit('synthetic', key=clip.key, texts={f'{p}_{c}': row[i]['text']
                                              for i, (p, c) in enumerate(MODES)})
    summary(rows)
    emit('completed', elapsed_s=round(clock()-start, 2),
         peak_both_variants_mib=round(psutil.Process().memory_info().peak_wset/1048576))


def supervise(args):
    from next_child import keep_child_local
    timeout = (280 if args.full else 155) if args.paced else (190 if args.full else 105)
    child = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', '-u', str(Path(__file__).resolve()),
                              '--measure', *sys.argv[1:]], stdin=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    job = None
    try:
        job = keep_child_local(child)
        return child.wait(timeout)
    except subprocess.TimeoutExpired:
        emit('incomplete', timeout_s=timeout)
        return 124
    finally:
        if job:
            job.Close()
        elif child.poll() is None:
            child.terminate()
        child.wait(5)


if __name__ == '__main__':
    sys.addaudithook(offline)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='Use all 16 synthetic clips')
    parser.add_argument('--paced', action='store_true', help='Replay the PCM in real time')
    parser.add_argument('--measure', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.measure:
        measure(args.full, args.paced)
    else:
        raise SystemExit(supervise(args))
