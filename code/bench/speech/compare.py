"""Compare GigaAM v4 decoding modes on fixed Piper stimuli, entirely in memory."""
import audioop
from base64 import b64decode, b64encode
from dataclasses import dataclass
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter as clock


ROOT = Path(__file__).resolve().parents[2]
PACKET = 1280  # 40 ms, 16 kHz, mono signed 16-bit PCM


@dataclass(frozen=True)
class Clip:
    key: str
    first: str
    rest: str
    gap: int
    speed: float


CLIPS = (
    Clip('flow1', 'Загляни в заметки про рассаду', 'прокрути до середины и вернись к списку', 0, .98),
    Clip('flow2', 'Перелистни на соседнюю справа', 'а теперь чуть ниже и ещё немножко', 100, 1.05),
    Clip('flow3', 'Выбери расписание автобусов', 'покажи откуда они отправляются вечером', 200, .90),
    Clip('flow4', 'Видишь там раздел о ремонте', 'отыщи в нём сколько продлится гарантия', 300, 1.00),
    Clip('repair1', 'Покажи как растёт шалфей', 'хотя нет я имела в виду мяту', 0, 1.05),
    Clip('repair2', 'Переключись на шестую', 'погоди четвёртая же нужна', 100, .98),
    Clip('repair3', 'В самый верх пожалуйста', 'ой наоборот к нижнему краю', 200, 1.00),
    Clip('repair4', 'Давай откроем ежедневник', 'нет я передумала оставь как есть', 300, .90),
    Clip('join1', 'Мне нужна вкладка про грибы', 'там внизу должна быть таблица', 0, .90),
    Clip('join2', 'А на странице о туризме', 'где указано время отъезда', 100, 1.00),
    Clip('join3', 'Вернись к задаче по физике', 'у неё справа есть подсказка', 200, 1.05),
    Clip('join4', 'Теперь мы на странице с обзором', 'покажи в ней отзывы о поездке', 300, .98),
    Clip('mixed1', 'Найди вкладку с GitHub', 'посмотри какая лицензия у проекта', 0, 1.00),
    Clip('mixed2', 'Покажи настройки для USB', 'только ничего там не меняй', 100, .90),
    Clip('mixed3', 'Перейди в окно с PowerPoint', 'а после вернись сюда', 200, .98),
    Clip('mixed4', 'Нужна страница про Wi-Fi', 'там есть раздел с названием Bluetooth', 300, 1.05),
)


def offline(event, _args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline benchmark')


def generate():
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig

    ort.set_seed(9157)
    voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    for clip in CLIPS:
        for part in (clip.first, clip.rest):
            samples = b''.join(chunk.audio_int16_bytes for chunk in voice.synthesize(
                part, SynthesisConfig(length_scale=clip.speed)))
            pcm = audioop.ratecv(samples, 2, 1, voice.config.sample_rate, 16000, None)[0]
            voiced = [i for i in range(0, len(pcm), 320) if audioop.rms(pcm[i:i+320], 2) > 100]
            sys.stdout.buffer.write(b64encode(pcm[voiced[0]:voiced[-1]+320])+b'\n')


def packets():
    # Do not keep Piper's runtime or native thread pool in the Torch process.
    from next_child import keep_child_local
    child = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(Path(__file__).resolve()),
                              '--synthesize'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    job = None
    try:
        job = keep_child_local(child)
        data, _ = child.communicate(timeout=90)
        if child.returncode:
            raise RuntimeError('Piper failed')
    finally:
        if child.poll() is None:
            child.terminate()
        child.wait(5)
        if job:
            job.Close()
    parts = [b64decode(row, validate=True) for row in data.splitlines()]
    assert len(parts) == 2*len(CLIPS)
    for clip, a, b in zip(CLIPS, parts[::2], parts[1::2]):
        assert len(a) and len(b) and not (len(a) % 2 or len(b) % 2)
        audio = a + bytes(32*clip.gap) + b
        yield clip, audio + bytes(-len(audio) % PACKET), len(a)/32, len(audio)/32


def words(text):
    return ''.join(c if c.isalnum() else ' ' for c in text.casefold().replace('ё', 'е')).split()


def edits(reference, hypothesis):
    row = list(range(len(hypothesis)+1))
    for i, wanted in enumerate(reference, 1):
        previous, row = row, [i]
        for j, got in enumerate(hypothesis, 1):
            row.append(min(row[-1]+1, previous[j]+1, previous[j-1]+int(wanted != got)))
    return row[-1]


def assess(clip, text):
    first, rest = words(clip.first), words(clip.rest)
    ref, got = first+rest, words(text)
    boundary = first[-2:]+rest[:2]
    return dict(word_errors=edits(ref, got), words=len(ref), exact=int(got == ref),
                boundary=int(any(got[i:i+4] == boundary for i in range(len(got)))),
                tail=int(got[-3:] == ref[-3:]),
                char_errors=edits(''.join(ref), ''.join(got)), chars=len(''.join(ref)))


def samples(pcm):
    import torch
    return torch.frombuffer(bytearray(pcm), dtype=torch.int16).float()/32768


def streaming(model, pcm, first_ms, end_ms, clip, dual):
    from modeling_gigaam import GigaAMStreaming
    start = clock()
    decoder = GigaAMStreaming(model, 320)
    if not dual:
        del decoder._decoders['raw']
    at = (clock()-start)*1000
    result = {k: '' for k in decoder._decoders}
    complete, continuation = {}, {}
    first = words(clip.first)
    resumed = words(clip.rest)[:2]
    calls = []
    backlog = 0.
    for offset in range(0, len(pcm), PACKET):
        t = clock()
        delta = decoder.transcribe_partial(samples(pcm[offset:offset+PACKET]))
        duration = 1000*(clock()-t)
        calls.append(duration)
        arrives = (offset+PACKET)/32
        at = max(arrives, at)+duration
        backlog = max(backlog, at-arrives)
        for name, update in delta.items():
            result[name] += update.text
            if update.text and (name not in complete or name not in continuation):
                text = result[name]
                tokens = words(text)
                if name not in complete and tokens[:len(first)] == first and (
                        len(tokens) > len(first) or text and not text[-1].isalnum()):
                    complete[name] = round(at-first_ms, 1)
                if name not in continuation and arrives > first_ms+clip.gap:
                    # Require a following boundary so a partial word cannot count.
                    finished = tokens if not text[-1].isalnum() else tokens[:-1]
                    if any(finished[i:i+2] == resumed for i in range(len(finished))):
                        continuation[name] = round(at-first_ms-clip.gap, 1)
    t = clock()
    delta = decoder.flush()
    flush = 1000*(clock()-t)
    result = {k: v+delta[k].text for k, v in result.items()}
    return dict(text=result, compute=round(sum(calls)+flush, 1), flush=round(flush, 1),
                first=complete, continuation=continuation,
                peak=round(max(calls), 1), lag=round(backlog, 1),
                final=round(at+flush-end_ms, 1))


def full(model, pcm):
    """Same loaded weights. A fresh bidirectional forward pass, then two decoders."""
    import torch
    assert model.encoder.dual_mode and -1 in model.encoder._context_modes
    with torch.inference_mode():
        start = clock()
        waveform = samples(pcm).unsqueeze(0)
        lengths = torch.tensor([waveform.shape[-1]])
        encoded, lengths = model(waveform, lengths, future_context_ms=None)
        features = clock()
        result, costs = {}, {}
        for name in ('e2e', 'raw'):
            t = clock()
            result[name] = model._decode_head(model.heads[name], model.decodings[name],
                                              encoded, lengths)[0][0]
            costs[name] = round(1000*(clock()-t), 1)
        return dict(text=result, encoder=round(1000*(features-start), 1), heads=costs,
                    compute=round(1000*(clock()-start), 1))


def stats(values):
    values = sorted(values)
    if not values:
        return None
    return dict(median=round(median(values), 1), p95=values[ceil(.95*len(values))-1],
                max=values[-1])


def summarize(rows):
    modes = [('single', 'e2e'), ('dual', 'e2e'), ('dual', 'raw'), ('full', 'e2e'), ('full', 'raw')]
    print('ordered_hash_digest', sha256(''.join(r['pcm_sha256'] for r in rows).encode('ascii')).hexdigest())
    for mode, head in modes:
        scores = [assess(clip, row[mode]['text'][head]) for clip, row in zip(CLIPS, rows)]
        totals = {k: sum(s[k] for s in scores) for k in scores[0]}
        totals.update(wer=round(100*totals['word_errors']/totals['words'], 2),
                      cer=round(100*totals['char_errors']/totals['chars'], 2),
                      same_as_single=sum(words(r['single']['text']['e2e']) == words(r[mode]['text'][head])
                                         for r in rows))
        if mode != 'full':
            delays = [r[mode]['first'][head] for r in rows if head in r[mode]['first']
                      and r['first_end']+r[mode]['first'][head] < r['end']]
            second = [r[mode]['continuation'][head] for c, r in zip(CLIPS, rows)
                      if head in r[mode]['continuation']
                      and r['first_end']+c.gap+r[mode]['continuation'][head] < r['end']]
            totals.update(early=len(delays), first_delay=stats(delays),
                          continued=len(second), next_two_ms=stats(second))
        print(mode, head, json.dumps(totals), flush=True)
    for mode in ('single', 'dual', 'full'):
        data = [r[mode] for r in rows]
        keys = ('compute', 'encoder') if mode == 'full' else ('compute', 'peak', 'lag', 'flush', 'final')
        summary = {k: stats([d[k] for d in data]) for k in keys}
        summary['rtf'] = round(sum(d['compute'] for d in data)/sum(r['end'] for r in rows), 3)
        if mode == 'full':
            for head in ('e2e', 'raw'):
                summary[head] = stats([round(d['encoder']+d['heads'][head], 1) for d in data])
            summary['after_stream'] = stats([round(d['compute']+r['single']['final'], 1)
                                             for r, d in zip(rows, data)])
        print(mode, json.dumps(summary), flush=True)


def run():
    from next_giga import load
    import psutil
    proc = psutil.Process()
    start = clock()
    cases = list(packets())
    print('synthesis_ms', round(1000*(clock()-start)), 'count', len(cases), flush=True)
    t = clock()
    model = load()
    print('load_ms', round(1000*(clock()-t)), 'device', model._device, flush=True)
    warm = bytes(PACKET*12)
    for dual in (False, True):
        streaming(model, warm, 0, len(warm)/32, CLIPS[0], dual)
    full(model, warm)
    rows = []
    t = clock()
    for i, (clip, pcm, first, end) in enumerate(cases):
        row = dict(key=clip.key, first_end=first, end=end, pcm_sha256=sha256(pcm).hexdigest())
        for dual in ((True, False) if i % 2 else (False, True)):
            row['dual' if dual else 'single'] = streaming(model, pcm, first, end, clip, dual)
        row['full'] = full(model, pcm)
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    print('trials_ms', round(1000*(clock()-t)), 'audio_ms', sum(row['end'] for row in rows),
          'peak_rss_mib', round(proc.memory_info().peak_wset/1048576), flush=True)
    summarize(rows)


if __name__ == '__main__':
    sys.addaudithook(offline)
    if sys.argv[1:] == ['--synthesize']:
        generate()
    elif len(sys.argv) == 1:
        run()
    else:
        raise SystemExit('No external input accepted')
