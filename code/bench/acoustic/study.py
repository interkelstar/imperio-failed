"""Fit two shadow heads and replay synthetic 40 ms packets. No application imports."""
import argparse
from base64 import b64decode
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter as clock, process_time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT/'src')]
from render import conditions, data, offline
from score import Point, Trial, advance, calibrate, check, score

PACKET = 1280
CONTEXT = 160
SEED = 48732


@dataclass(frozen=True)
class Clip:
    kind: str
    pcm: bytes
    prefix: float | None
    tail: float | None
    end: float


def emit(**values):
    print(json.dumps(values, allow_nan=False), flush=True)


def child(script, flag):
    from next_child import keep_child_local
    proc = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', str(script), flag],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    job = None
    try:
        job = keep_child_local(proc)
        raw, _ = proc.communicate(timeout=150)
        if proc.returncode:
            raise RuntimeError('Synthetic rendering failed')
        return raw
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=5)
        if job:
            job.Close()


def synth(name):
    lines = child(HERE/'render.py', '--'+name).splitlines()
    for spec, raw in zip(conditions(name), lines, strict=True):
        i, kind, _, _, gap, _ = spec
        row = json.loads(raw)
        pcm = b64decode(row['pcm'], validate=True)
        start, tail, end = row['prefix_ms'], row['tail_ms'], row['end_ms']
        if (row['index'] != i or row['kind'] != kind or not pcm or len(pcm)/32 != end
                or sha256(pcm).hexdigest() != row['sha256']
                or (name == 'single' and (start is not None or tail is not None))
                or (name != 'single' and not (0 < start <= tail < end and start+gap == tail))):
            raise RuntimeError('Unexpected waveform')
        yield Clip(kind, pcm, start, tail, end)


def historical(name):
    # Two published single-render studies only. Judge intent coarsely by the
    # independent first transition, never by inspecting the original wording.
    sys.path.insert(0, str(ROOT/'bench/timeline'))
    from replay import RUNS, read
    pin, = [pin for pin in RUNS if pin[0] == name]
    original = read(*pin)
    audio = json.loads(child(ROOT/'bench'/(name+'_holdout')/'sound.py', '--render'))
    for row in original:
        if row.get('kind') == 'dependency' and row.get('blocked_by'):
            # A failed prerequisite prevented playback. It is still a failed
            # product request but has no observed packet stream to replay.
            continue
        if not row['full_audio']:
            continue
        case = row['case']
        raw, _, end, _ = audio[case['key']]
        pcm = b64decode(raw, validate=True)
        if sha256(pcm).hexdigest() != row['pcm_sha256']:
            raise RuntimeError('Unexpected historical audio')
        transitions = case['transitions']
        kind = ('control' if not transitions else
                'tab' if transitions[0] in row['before'].get('order', ()) else 'other')
        yield Clip(kind, pcm, None, None, end)


def prepare(names):
    clips = {}
    for name in names:
        start = clock()
        rows = list(historical(name) if name in ('orbit', 'link') else synth(name))
        digest = sha256(b''.join(sha256(r.pcm).digest() for r in rows)).hexdigest()
        emit(stage='render', group=name, counts=Counter(r.kind for r in rows),
             seconds=round(clock()-start, 2), pcm_seconds=round(sum(r.end for r in rows)/1000, 3),
             ordered_sha256=digest)
        clips[name] = rows
    return clips


def recognizer():
    from next_giga import DesktopDecoder, load
    model = load()  # Installs the development Torch path for this process.
    import torch
    from torch.ao.nn.quantized.dynamic import Linear
    from torch.ao.quantization import quantize_dynamic
    active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    expected = {k for k, m in active.named_modules() if type(m) is torch.nn.Linear}
    quantize_dynamic(active, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
    if not expected or expected != {k for k, m in active.named_modules() if isinstance(m, Linear)}:
        raise RuntimeError('Incomplete encoder quantization')
    warm = DesktopDecoder(model)
    for _ in range(12):
        warm.feed(bytes(PACKET))
    warm.finish()
    if warm.stream.future_context_ms != CONTEXT:
        raise RuntimeError('Unexpected streaming context')
    return model


def batched(torch, model, clips):
    # Fit only. Dynamic quantization can differ even with a chunk attention mask.
    from next_giga import DesktopDecoder
    stream = DesktopDecoder(model).stream
    group = stream._chunk_size
    extra = (stream._nfft-stream._hop + 639)//640 * 40
    ordered = sorted(clips, key=lambda r: len(r.pcm))
    for pos in range(0, len(ordered), 4):
        rows = ordered[pos:pos+4]
        wave = [torch.frombuffer(bytearray(r.pcm), dtype=torch.int16).float()/32768 for r in rows]
        lengths = torch.tensor([w.numel() for w in wave])
        with torch.no_grad():
            state, lengths = model(torch.nn.utils.rnn.pad_sequence(wave, batch_first=True),
                                   lengths, future_context_ms=CONTEXT)
        for r, x, n in zip(rows, state, lengths, strict=True):
            count = min(int(n)//group, int((r.end-extra)//CONTEXT))
            if count <= 0 or count*group > x.shape[-1]:
                raise RuntimeError('Unexpected training lengths')
            yield r, [CONTEXT*(i+1)+extra for i in range(count)], (
                x[:, :count*group].reshape(x.shape[0], count, group).mean(-1).T.contiguous())


def stream(torch, model, clip, heads=None):
    from next_giga import DesktopDecoder
    start = clock()
    decoder = DesktopDecoder(model)
    setup = (clock()-start)*1000
    features, arrivals = [], []
    heads = heads or {}
    traces = {k: [] for k in heads}
    hidden = dict.fromkeys(heads)
    done, peak = dict.fromkeys(heads, 0.), dict.fromkeys(heads, 0.)
    prior, revision = '', 0
    # The optional language projection is the final transform before RNN-T.
    fusion = model.language_fusion
    def received(_, inputs, output):
        frames = output if fusion is not None else output[0]
        if frames.shape[-1]:
            features.append(frames[0].mean(-1))
    hook = (fusion if fusion is not None else model.encoder).register_forward_hook(received)
    try:
        # Never borrow flush or padding from an utterance endpoint.
        with torch.inference_mode():
            for end in range(PACKET, len(clip.pcm)+1, PACKET):
                at = end/32
                t = clock()
                old = len(features)
                text = decoder.feed(clip.pcm[end-PACKET:end]).strip()
                decoder.markers()
                cost = (clock()-t)*1000 + (setup if end == PACKET else 0.)
                for k in heads:
                    peak[k] = max(peak[k], done[k]-at)
                    done[k] = max(done[k], at)+cost
                if old == len(features):
                    if text != prior:
                        raise RuntimeError('Unexpected text without encoder output')
                    continue
                if len(features) != old+1:
                    raise RuntimeError('Multiple acoustic emissions in one packet')
                arrivals.append(at)
                growing = bool(prior and text != prior and text.startswith(prior))
                revision += int(text != prior)
                prior = text
                for k, head in heads.items():
                    t = clock()
                    logits, hidden[k] = head(features[-1][None, None, :], hidden[k])
                    probability = logits.sigmoid().item()
                    elapsed = (clock()-t)*1000
                    done[k] += elapsed
                    traces[k].append(Point(at, done[k], elapsed, probability, revision, growing))
    finally:
        hook.remove()
    if not heads:
        return clip, arrivals, torch.stack(features)
    return {k: Trial(clip.kind, clip.prefix, clip.tail, clip.end, peak[k], tuple(v))
            for k, v in traces.items()}


def fit(torch, batches):
    class Head(torch.nn.Module):
        def __init__(self, width, recurrent):
            super().__init__()
            self.scale = torch.nn.LayerNorm(width, elementwise_affine=False)
            self.memory = torch.nn.GRU(width, 48, batch_first=True) if recurrent else None
            self.read = torch.nn.Linear(48 if recurrent else width, 1)

        def forward(self, x, h=None):
            x = self.scale(x)
            if self.memory is not None:
                x, h = self.memory(x, h)
            return self.read(x).squeeze(-1), h

    xs, ys = [], []
    for clip, arrivals, states in batches:
        targets = []
        for at in arrivals:
            if clip.kind == 'repair' and clip.tail <= at < clip.tail+320:
                targets.append(-1.)
            elif (clip.kind == 'tab' and at >= clip.prefix or
                  clip.kind == 'repair' and clip.prefix <= at < clip.tail):
                targets.append(1.)
            else:
                targets.append(0.)
        xs.append(states)
        ys.append(torch.tensor(targets))
    X = torch.nn.utils.rnn.pad_sequence(xs, batch_first=True)
    Y = torch.nn.utils.rnn.pad_sequence(ys, batch_first=True, padding_value=-1.)
    ratio = (Y == 0).sum() / (Y == 1).sum()
    heads = {}
    for name in ('frame', 'gru'):
        torch.manual_seed(SEED)
        head = Head(X.shape[-1], name == 'gru')
        opt = torch.optim.AdamW(head.parameters(), lr=.002, weight_decay=.03)
        for epoch in range(24):
            for ix in torch.randperm(len(xs)).split(16):
                opt.zero_grad(set_to_none=True)
                pred, _ = head(torch.nn.functional.dropout(X[ix], p=.2))
                valid = Y[ix] >= 0
                loss = torch.nn.functional.binary_cross_entropy_with_logits(
                    pred[valid], Y[ix][valid], pos_weight=ratio)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(head.parameters(), 1.)
                opt.step()
        heads[name] = head.eval()
        # A change in the future must not change earlier readouts.
        with torch.inference_mode():
            full, _ = head(X[:1])
            h = None
            for i in range(X.shape[1]):
                now, h = head(X[:1, i:i+1], h)
                torch.testing.assert_close(now[0, 0], full[0, i], atol=2e-5, rtol=2e-5)
        emit(stage='fit', head=name, parameters=sum(p.numel() for p in head.parameters()),
             positives=int((Y == 1).sum()), negatives=int((Y == 0).sum()))
    return heads


def run(args):
    names = ['fit', 'cal', 'held']
    if args.single:
        names.append('single')
    if args.transfer:
        names.extend(['link', 'orbit'])
    if sys.flags.optimize or Path(sys.executable).resolve() != ROOT/'.local/py/python.exe':
        raise SystemExit('Use the isolated development runtime without optimization')
    if {a+' '+b for _, a, b in data('held')} & {
            a+' '+b for group in ('fit', 'cal') for _, a, b in data(group)}:
        raise ValueError('Repeated utterance across partitions')
    start = clock()
    clips = prepare(names)
    model = recognizer()
    import torch
    import psutil
    emit(stage='ready', seconds=round(clock()-start, 2), torch=torch.__version__,
         threads=torch.get_num_threads(), fit='stream' if args.exact_fit else 'batch')
    t = clock()
    waves = clips.pop('fit')
    rows = ((stream(torch, model, c) for c in waves) if args.exact_fit
            else batched(torch, model, waves))
    heads = fit(torch, rows)
    emit(stage='trained', seconds=round(clock()-t, 2))
    strict = {}
    for group, examples in clips.items():
        t, cpu = clock(), process_time()
        records = [stream(torch, model, clip, heads) for clip in examples]
        emit(stage='replay', group=group, seconds=round(clock()-t, 2),
             cpu_seconds=round(process_time()-cpu, 2))
        for k in heads:
            trials = [r[k] for r in records]
            if group == 'cal':
                strict[k] = calibrate(trials)
            for mode, threshold in [('fixed', .5), ('strict', strict[k])]:
                report = score(trials, threshold)
                if group == 'held' and mode == 'strict' and k == 'gru':
                    report['advance_to_shadow'] = advance(report)
                emit(stage='score', group=group, head=k, mode=mode, **report)
    emit(stage='finished', seconds=round(clock()-start, 2),
         peak_MiB=round(psutil.Process().memory_info().peak_wset/2**20))


if __name__ == '__main__':
    sys.addaudithook(offline)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measure', action='store_true', help='Run local synthesis and acoustic inference')
    parser.add_argument('--single', action='store_true', help='Add continuous held synthesis without labels in time')
    parser.add_argument('--transfer', action='store_true', help='Add published Link and Orbit synthetic clips')
    parser.add_argument('--exact-fit', action='store_true', help='Use packetwise training features too')
    args = parser.parse_args()
    if not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        parser.error('Use -I -B -X utf8')
    check()
    for name in ('fit', 'cal'):
        specs = list(conditions(name))
        for kind, total in Counter(r[1] for r in specs).items():
            assert Counter(r[4] for r in specs if r[1] == kind) == dict.fromkeys((0, 100, 200, 300), total//4)
    if args.measure:
        run(args)
    else:
        emit(stage='offline-check', fit=len(data('fit')), cal=len(data('cal')))
