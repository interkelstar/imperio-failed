"""Replay only already disclosed synthetic PCM. No UI, microphone or actions."""
from base64 import b64decode
from hashlib import sha256
import json
from math import ceil, log
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter as clock, process_time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT/'bench/speech')]
from compare import PACKET, edits, offline, words
from search import Beam, SharedFrames

PINS = (
    ('arbor', '1798453293301889100',
     'ed0c6a19f940469a7d6429546ef67ac86b698ca8a14a8d0c19fb5ee10b802c06',
     'de4602ac4a9d78c00f5acbc2c713ac1ce61c251104106a7f40d09aecbf64f001'),
    ('marquee', '1798455904670519300',
     '487a535c9ed017a8f2a179dd3d6ebfcd88c18e05b7fb7e8e029f5fbe2ed01741',
     '515d678e6f50b0764c98dd4b3a7ecb88e664521312f8e003ada7fce4d0445450'),
    ('mailroom', '1798461367061540800',
     '40522002437040fa657a80be49dd9208d112948ff31c32ffe89444068ccd2785',
     '101b7a3ba5cf0253571e1b72d6d5a571e5b597439fc9fdf3ea116100de83220b'),
)
WIDTH = 4
GAP = log(10.)

# Analysis labels only. Spoken requests for unavailable facts still ask
# for information. The recognizer never receives a label, text or key.
WITHHOLD = set('b196 b203 b206 q210 q211 q214 b220 b227 b228 q235 q237 q238 '
               'b244 b247 b252 b256 q261 w264 w265'.split())
REPAIR = set('b195 b204 q209 b219 b230 q233 b243 b251 q259'.split())


def emit(event, **values):
    print(json.dumps(dict(event=event, **values), ensure_ascii=False, allow_nan=False), flush=True)


def render(script):
    from next_child import keep_child_local
    proc = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', script, '--render'],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    job = None
    try:
        job = keep_child_local(proc)
        output, _ = proc.communicate(timeout=150)
        if proc.returncode:
            raise RuntimeError('Synthetic render failed')
        return json.loads(output)
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(5)
        if job:
            job.Close()


def recordings(smoke):
    seen = set()
    for group, stamp, receipts, generator in (PINS[:1] if smoke else PINS):
        source = ROOT/'bench'/(group+'_holdout')
        archive = (source/'evidence'/f'trial-{stamp}.jsonl').read_bytes()
        script = source/'sound.py'
        if sha256(archive).hexdigest() != receipts or sha256(script.read_bytes()).hexdigest() != generator:
            raise RuntimeError('Unexpected trial or synthesizer')
        samples = render(script)
        for line in archive.splitlines():
            trial = json.loads(line)
            key = trial['case']['key']
            if not trial.get('full_audio'):
                emit('excluded', key=key, reason='no complete source audio')
                continue
            encoded, first, end, takes = samples[key]
            pcm = b64decode(encoded, validate=True)
            digest = sha256(pcm).hexdigest()
            if (digest != trial['pcm_sha256'] or len(pcm) % PACKET or not pcm
                    or first != end or end != trial['speech_end'] or len(takes) != 1
                    or takes[0]['chunks'] != 1 or not 0 <= len(pcm)/32-end < 40):
                raise RuntimeError(f'PCM integrity error on {key}')
            if digest in seen:
                emit('excluded', key=key, reason='duplicate PCM', sha256=digest)
                continue
            seen.add(digest)
            if not smoke or key in ('b191', 'b195', 'b203'):
                phrase, = trial['case']['phrase']
                yield key, phrase, pcm, end


def common_prefix(texts):
    # Ignore the potentially unfinished trailing word in every reading.
    prefix = []
    for group in zip(*(words(text)[:-1] for text in texts)):
        if len(set(group)) != 1:
            break
        prefix.append(group[0])
    return prefix


def close_readings(choices):
    return [text for text, value in choices if choices[0][1] - value <= GAP]


def observe(model, pcm):
    from next_giga import DesktopDecoder, RIGHT_CONTEXT_PACKETS
    decoder = DesktopDecoder(model)
    tap = SharedFrames(decoder)
    beam = Beam(tap, WIDTH)
    current = [('', 0.)]
    samples = []
    extra = []
    greedy_clock = combined_clock = greedy_age = combined_age = 0.
    cpu = process_time()

    def consume():
        nonlocal current
        if tap.pending:
            start = clock()
            current = beam.consume()
            extra.append(1000*(clock()-start))
        if beam.frames != decoder.stream.decoder_states[decoder.head].frame_offset:
            raise RuntimeError('Decoder frame mismatch')

    for offset in range(0, len(pcm), PACKET):
        due = (offset+PACKET)/32
        greedy_age = max(greedy_age, greedy_clock-due)
        combined_age = max(combined_age, combined_clock-due)
        start = clock()
        text = decoder.feed(pcm[offset:offset+PACKET])
        decoder.markers()
        greedy_clock = max(due, greedy_clock)+1000*(clock()-start)
        emitted = bool(tap.pending)
        consume()
        combined_clock = max(due, combined_clock)+1000*(clock()-start)
        if emitted:
            samples.append((greedy_clock, combined_clock, text.strip(), close_readings(current)))
    # Standardize the release experiment, including 160 ms right context.
    # Never count the tail or a full-context pass as a live observation.
    padding = []
    start = clock()
    for _ in range(RIGHT_CONTEXT_PACKETS):
        padding.append(decoder.feed(bytes(PACKET)).strip())
        consume()
    final = decoder.finish().strip()
    consume()
    flush_ms = 1000*(clock()-start)
    start = clock()
    full = decoder.rescore()
    full_ms = 1000*(clock()-start)
    stats = dict(greedy_age_ms=round(greedy_age, 2), combined_age_ms=round(combined_age, 2),
                 flush_ms=round(flush_ms, 2), full_ms=round(full_ms, 2),
                 extra_ms=round(sum(extra), 2), cpu_s=round(process_time()-cpu, 3),
                 frames=beam.frames, live_chunks=len(samples))
    return samples, padding, final, full, current, extra, stats


def score(key, reference, pcm, end, observation):
    from desk_session import freeze, automatic_text
    samples, padding, greedy, full, choices, extra, stats = observation
    def veto(text):
        return freeze(automatic_text(text))

    ref = words(reference)
    fields = ['greedy', 'consensus']
    first = dict.fromkeys(fields)
    last = dict.fromkeys(fields, ())
    good = dict.fromkeys(fields, 0)
    wrong = dict.fromkeys(fields, 0)
    for single, joint, text, near in samples:
        for mode, ms, variants in (('greedy', single, [text]), ('consensus', joint, [text, *near])):
            if ms >= end:
                continue
            if first[mode] is None and any(map(veto, variants)):
                first[mode] = round(ms, 2)
            prefix = tuple(common_prefix(variants))
            if len(prefix) >= 3 and last[mode] != prefix:
                good[mode] += int(list(prefix) == ref[:len(prefix)])
                wrong[mode] += int(list(prefix) != ref[:len(prefix)])
            last[mode] = prefix

    last_text, last_near = samples[-1][2:] if samples else ('', [])
    significant = close_readings(choices)
    baseline = any(map(veto, [last_text, *padding, greedy, full]))
    alternative = any(map(veto, [*last_near, *significant]))
    variants = dict(greedy=greedy, beam=choices[0][0], full=full)
    error = {k: edits(ref, words(v)) for k, v in variants.items()}
    error['oracle'] = min(edits(ref, words(text)) for text, _ in choices)
    tail = {k: words(v)[-2:] == ref[-2:] for k, v in variants.items()}
    tail['oracle'] = any(words(text)[-2:] == ref[-2:] for text, _ in choices)
    group = 'withhold' if key in WITHHOLD else 'repair' if key in REPAIR else 'other'
    row = dict(key=key, group=group, sha256=sha256(pcm).hexdigest(), words=len(ref), errors=error,
               tail=tail, veto_gold=veto(reference), veto_baseline=baseline,
               veto_added=alternative and not baseline, veto_flush=veto(greedy),
               veto_beam=any(map(veto, significant)), first_veto_ms=first,
               prefix_hits=good, prefix_misses=wrong, end_ms=end,
               alternatives=[(t, round(choices[0][1]-p, 4)) for t, p in choices],
               reference=reference, **variants, **stats)
    emit('case', **row)
    return row, extra


def summarize(rows, extra):
    for group in ('all', 'withhold', 'repair', 'other'):
        selected = [r for r in rows if group == 'all' or group == r['group']]
        if not selected:
            continue
        def ids(condition):
            return [r['key'] for r in selected if condition(r)]
        scores = {}
        for mode in ('greedy', 'beam', 'oracle', 'full'):
            errors = [r['errors'][mode] for r in selected]
            scores[mode] = dict(edits=sum(errors), exact=errors.count(0),
                                tail=sum(r['tail'][mode] for r in selected))
        early = {}
        for mode in ('greedy', 'consensus'):
            early[mode] = dict(hits=sum(r['prefix_hits'][mode] > 0 for r in selected),
                               wrong=sum(r['prefix_misses'][mode] > 0 for r in selected),
                               veto=ids(lambda r: r['first_veto_ms'][mode] is not None))
        emit('result', group=group, n=len(selected), words=sum(r['words'] for r in selected),
             scores=scores, early=early, veto_gold=ids(lambda r:r['veto_gold']),
             veto_baseline=ids(lambda r:r['veto_baseline']),
             added=ids(lambda r:r['veto_added']),
             greedy_lost=ids(lambda r:r['veto_gold'] and not r['veto_flush']),
             recovered=ids(lambda r:r['veto_gold'] and not r['veto_flush'] and r['veto_beam']),
             gained_tail=ids(lambda r:r['tail']['beam'] and not r['tail']['greedy']),
             lost_tail=ids(lambda r:r['tail']['greedy'] and not r['tail']['beam']))
    emit('timing', utterances=len(rows), additional_chunks=len(extra),
         extra_median_ms=round(median(extra), 2),
         extra_p95_ms=round(sorted(extra)[ceil(.95*len(extra))-1], 2),
         extra_peak_ms=round(max(extra), 2),
         greedy_peak_age_ms=max(r['greedy_age_ms'] for r in rows),
         combined_peak_age_ms=max(r['combined_age_ms'] for r in rows),
         cpu_s=round(sum(r['cpu_s'] for r in rows), 2),
         pcm_s=round(sum(r['end_ms'] for r in rows)/1000, 2))


def run(smoke):
    from next_giga import load
    clips = list(recordings(smoke))
    if not clips:
        raise RuntimeError('No recordings')
    model = load()
    import torch
    from torch.ao.quantization import quantize_dynamic
    active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    quantize_dynamic(active, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
    observe(model, clips[0][2])
    results, extra = [], []
    for key, reference, pcm, end in clips:
        row, durations = score(key, reference, pcm, end, observe(model, pcm))
        results.append(row)
        extra.extend(durations)
    summarize(results, extra)


if __name__ == '__main__':
    if (sys.argv[1:] not in (['--smoke'], ['--measure']) or not sys.flags.isolated
            or not sys.dont_write_bytecode or not sys.flags.utf8_mode
            or Path(sys.executable).resolve() != ROOT/'.local/py/python.exe'):
        raise SystemExit('Use the private development interpreter with -I -B -X utf8 --smoke or --measure')
    sys.addaudithook(offline)
    import pywin32_bootstrap
    import win32api
    import win32event
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Input owner already active')
        run(sys.argv[1] == '--smoke')
    finally:
        mutex.Close()
