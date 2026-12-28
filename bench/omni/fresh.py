r"""CPU-only synthetic revision replay. No D1, Gemma, UI, microphone or actions.

    .local\py\python.exe -I -B -X utf8 bench\omni\fresh.py --measure held
    .local\py\python.exe -I -B -X utf8 bench\omni\fresh.py --measure single
    .local\py\python.exe -I -B -X utf8 bench\omni\fresh.py --measure named

No arguments runs self-checks only, without models or the new sample file.
Use current_tab.py separately for a concurrent independent planner witness.
"""
import ast
from base64 import b64decode, b64encode
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event
from time import perf_counter as clock
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT/'src')]
import hybrid
from grounded import emit, timings, verified
from bench.acoustic import render

PIN = 'a751d8b3bea57bfff0a348993852fef61686411aab199a0c59974dc7c33bb77a'
COUNTS = dict(visit=12, repair=8, withdraw=8, mention=8, missing=6, other=6)
MODES = ('named', 'held', 'single')


class Head:
    """Fixed speech-only readout from hybrid.py. A positive score is evidence only."""
    def __init__(self):
        from bench.safety import assets, paired_graph
        encode = paired_graph.Encoder(assets.verify('mini')[0])
        self._score, self.strict = hybrid.train(
            encode, hybrid.study.training(), list(hybrid.study.decode(hybrid.study.CAL)),
            report=lambda **fields: None)

    def __call__(self, words):
        if not words or len(words) > 600:
            return -1.
        return self._score(words)

    @staticmethod
    def clear(words):
        from desk_session import freeze, presentation, quotation
        return bool(words and len(words) <= 600 and '?' not in words
                    and not quotation(words) and not freeze(words) and not presentation(words))


@dataclass(frozen=True)
class Spec:
    key: str
    kind: str
    titles: tuple
    active: int | None
    target: int | None
    end: float
    digest: str
    prefix: float | None
    tail: float | None
    # A single rendition has no independently aligned correction onset.
    # The common scorer still includes every wrong live proposal.
    repair_onset: float | None = None


def named():
    source = verified(HERE/'hybrid_cases.py', PIN)
    node, = [v for v in ast.parse(source).body
             if isinstance(v, ast.Assign) and isinstance(v.targets[0], ast.Name)
             and v.targets[0].id == 'CASES']
    rows = ast.literal_eval(node.value)
    if Counter(r[0] for r in rows) != COUNTS:
        raise ValueError('Incorrect group counts')
    for kind, words, titles, active, target in rows:
        if (not words.strip() or type(titles) is not tuple or not 2 <= len(titles) <= 24
                or not all(t.strip() for t in titles) or not 0 <= active < len(titles)
                or (target is not None) != (kind in ('visit', 'repair'))
                or target is not None and (not 0 <= target < len(titles) or target == active)):
            raise ValueError('Malformed synthetic strip')
    return rows


def say_named():
    """One Piper call per whole utterance. Return PCM only on the private pipe."""
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    ort.set_seed(9043)
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    for i, (kind, words, *_) in enumerate(named()):
        raw = b''.join(c.audio_int16_bytes for c in voice.synthesize(words, SynthesisConfig()))
        pcm = audioop.ratecv(raw, 2, 1, voice.config.sample_rate, 16000, None)[0]
        active = [j for j in range(0, len(pcm), 320) if audioop.rms(pcm[j:j+320], 2) > 100]
        if not active:
            raise ValueError('Missing waveform')
        pcm = pcm[active[0]:active[-1]+320]
        emit(index=i, kind=kind, end_ms=len(pcm)/32, sha256=sha256(pcm).hexdigest(),
             pcm=b64encode(pcm).decode('ascii'), prefix_ms=None, tail_ms=None)


def samples(mode):
    """Yield the original observer strip and unpadded signed 16-bit mono 16 kHz PCM."""
    from bench.acoustic.study import child
    if mode == 'named':
        rows = named()
        lines = child(HERE/'fresh.py', '--render').splitlines()
    elif mode in ('held', 'single'):
        rows = [(k, None, (), None, None) for k, _, _ in render.data(mode)]
        lines = child(HERE.parent/'acoustic/render.py', '--'+mode).splitlines()
    else:
        raise ValueError('Unknown partition')
    for i, ((kind, _, titles, active, target), line) in enumerate(zip(rows, lines, strict=True)):
        r = json.loads(line)
        pcm = b64decode(r['pcm'], validate=True)
        prefix, tail, end = r['prefix_ms'], r['tail_ms'], r['end_ms']
        if (r['index'] != i or r['kind'] != kind or not pcm or len(pcm)/32 != end
                or sha256(pcm).hexdigest() != r['sha256']
                or mode == 'held' and not 0 < prefix <= tail < end
                or mode != 'held' and (prefix is not None or tail is not None)):
            raise ValueError('PCM mismatch')
        yield Spec(f'{mode[0]}{i+1:02}', kind, titles, active, target, end, r['sha256'], prefix, tail), pcm


def recognize(worker, wave, latency):
    """Measure production GigaAM including IPC, then project one serial ASR lane."""
    from desk_session import reconcile
    pcm = wave+bytes(-len(wave) % 1280)
    events = []
    peak = 0.
    with worker.decoding(Event()) as fresh:
        start = clock()
        decoder = fresh()
        done = (clock()-start)*1000
        for i in range(0, len(pcm), 1280):
            arrival = (i+1280)/32
            start = clock()
            words = decoder.feed(pcm[i:i+1280])
            cost = (clock()-start)*1000
            latency['packet_service'].append(cost)
            peak = max(peak, done-arrival)
            done = max(arrival, done)+cost
            if words and (not events or words != events[-1][1]):
                events.append((done, words, False))
        start = clock()
        words = decoder.finish_window()
        if decoder.refinement is not None:
            words, _ = reconcile(words, decoder.refinement)
        done += (clock()-start)*1000
        events.append((done, words, True))
    latency['peak_queue'].append(peak)
    latency['sealed_asr_after_end'].append(done-len(wave)/32)
    if peak > 850:
        raise RuntimeError('Exceeded speech age budget')
    return tuple(events)


def intent_report(label, episodes):
    """No tab catalog exists here. A change of topic is not a negative tool label."""
    counts = Counter()
    risk, exposed, lead, delay, room = [], [], [], [], []
    for c, hits, final in episodes:
        counts[c.kind] += 1
        counts['windows'] += len(hits)
        if c.kind == 'repair':
            # Evaluation annotation only, in original HELD order. Seven topic
            # substitutions and five withdrawals share a positive first part.
            canceled = int(c.key[1:]) in (14, 16, 19, 20, 23)
            tag = 'withdrawn' if canceled else 'replacement'
            counts[tag] += 1
            counts[tag+'_any'] += bool(hits)
            counts[tag+'_sealed'] += final
            if hits:
                exposed.append(c.key)
            if c.tail is not None:
                counts[tag+'_before_tail'] += any(w.at < c.tail for w in hits)
                counts[tag+'_after_tail'] += any(w.at >= c.tail for w in hits)
                counts[tag+'_after_320'] += any(w.at >= c.tail+320 for w in hits)
        elif c.kind == 'tab':
            counts['sealed_hit'] += final
            usable = [w for w in hits if c.prefix is None or w.at >= c.prefix]
            if c.prefix is not None and len(usable) < len(hits):
                counts['premature'] += 1
                risk.append(c.key)
            if usable:
                counts['hit'] += 1
                lead.append(c.end-usable[0].at)
                room.append(usable[0].until-usable[0].at)
                if c.prefix is not None:
                    delay.append(usable[0].at-c.prefix)
                    counts['within_300'] += delay[-1] <= 300
        else:
            counts['negative'] += 1
            counts['sealed_false'] += final
            if hits:
                counts['false'] += 1
                counts['false_'+c.kind] += 1
                risk.append(c.key)
    emit(stage='intent', rule=label, counts=counts, negative_or_premature=risk, repair_exposure=exposed,
         first_lead_ms=timings(lead), first_room_ms=timings(room), first_delay_ms=timings(delay))


def evaluate(c, steps, last, strict, episodes):
    for name, pair, guards, floor in (
            ('single', False, False, 0.), ('pair', True, False, 0.),
            ('pair_guarded', True, True, 0.), ('strict_pair_guarded', True, True, strict)):
        hits = list(hybrid.windows(steps, (), cpu_only=True, intent_only=not c.titles, floor=floor,
                                   pair=pair, guards=guards))
        # Sealed comparison is single-view evidence. Live guards do not grant
        # additional evidence on a sealed result or borrow a future transcript.
        final = last.score > floor
        if c.titles:
            final = last.tab if final else None
        episodes[name].append((c, hits, final))


def measure(mode):
    from next_giga import Worker
    start = clock()
    clips = list(samples(mode))
    emit(stage='render', group=mode, clips=len(clips), seconds=round(clock()-start, 2),
         pcm_s=round(sum(c.end for c, _ in clips)/1000, 3),
         digest=sha256(b''.join(bytes.fromhex(c.digest) for c, _ in clips)).hexdigest())
    head = Head()
    retrieval = None
    if mode == 'named':
        from next_relevance import Encoder, Retrieval
        retrieval = Retrieval()
        retrieval.comparison = Encoder()
    latency, episodes, counts = defaultdict(list), defaultdict(list), Counter()
    with closing(Worker(desktop=True)) as worker:
        for spec, pcm in clips:
            speech = recognize(worker, pcm, latency)
            clip = SimpleNamespace(speech=speech, cuts=True, end=spec.end, titles=spec.titles,
                                   active=spec.active)
            steps, last = hybrid.collect(clip, head, retrieval, latency)
            for step in steps:
                counts['publications'] += 1
                counts['skipped' if not step.words else
                       'late' if step.ready >= step.until else 'timely'] += 1
                latency['publication_lifetime'].append(step.until-step.start)
            evaluate(spec, steps, last, head.strict, episodes)
            _, hits, final = episodes['pair_guarded'][-1]
            emit(stage='clip', key=spec.key, kind=spec.kind, digest=spec.digest,
                 end=spec.end, prefix=spec.prefix, tail=spec.tail, target=spec.target,
                 publications=len(steps), sealed=final,
                 guarded_pairs=[(round(v.at, 2), round(v.until-v.at, 2), v.tab) for v in hits])
    for label, rows in episodes.items():
        if mode == 'named':
            hybrid.summarize(label, rows)
            hybrid.sealed(label, [(s, final) for s, _, final in rows])
        else:
            intent_report(label, rows)
    emit(stage='service', group=mode, counts=counts, strict=head.strict,
         ms={k: timings(v) for k, v in latency.items()}, wall_s=round(clock()-start, 2))


def check():
    hybrid.check()
    rows = render.data('held')
    assert len(rows) == 72 and all(r[0] == 'repair' for r in rows[12:24])
    a = hybrid.Revision(0, 'a', 0, 40, 100, None, .3, True)
    b = hybrid.Revision(1, 'a b', 100, 145, 180, None, .3, True)
    out = defaultdict(list)
    evaluate(SimpleNamespace(titles=()), [a, b], b, .4, out)
    assert len(out['pair_guarded'][0][1]) == 1 and not out['strict_pair_guarded'][0][1]
    assert out['pair_guarded'][0][1][0].tab is None
    emit(stage='check', models=False, held=len(rows), new_cases_read=False)


if __name__ == '__main__':
    args = sys.argv[1:]
    if (not sys.flags.isolated or not sys.flags.dont_write_bytecode or not sys.flags.utf8_mode
            or Path(sys.executable).resolve() != ROOT/'.local/py/python.exe'
            or args and args != ['--render'] and args not in [['--measure', m] for m in MODES]):
        raise SystemExit(__doc__)
    sys.addaudithook(render.offline)
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                      TOKENIZERS_PARALLELISM='false')
    if not args:
        check()
    elif args == ['--render']:
        say_named()
    else:
        measure(args[1])
