r"""Compare GigaAM Desktop endings on fixed synthetic speech, without UI or capture.

Run .local\py\python.exe -I -B -X utf8 -u bench\speech\tails.py --trial
for JSON lines on stdout. --check exercises the metrics and framing without models.
Each arm replays identical 40 ms packets into a new production INT8 decoder.
Extra zero packets extend only that decoder, immediately before flush. No waiting,
publishing, microphone, user audio, screen observation or application controller.
"""
from base64 import b64decode, b64encode
from contextlib import closing, contextmanager
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
import subprocess
import sys
from threading import Event
from time import perf_counter as clock


HERE = Path(__file__).resolve()
BENCH = HERE.parents[1]
ROOT = BENCH.parent
if (not sys.flags.isolated or not sys.dont_write_bytecode
        or Path(sys.executable).resolve() != ROOT / '.local/py/python.exe'):
    raise SystemExit('Use the local development interpreter with -I -B')
sys.path[:0] = [str(BENCH / folder) for folder in ('speech', 'acceptance', 'portability', 'conversation')]
from compare import PACKET, edits, offline, stats, words
from cases import Case
from requests_blind import CASES as PORTABILITY
from hidden import CASES as CONVERSATION


EXTRA = (
    Case('z01', ('Подсвети синий маркер', 'нет, серый'), (), 1.07, 0),
    Case('z02', ('Покажи левую панель', 'нет, правую'), (), .92, 80),
    Case('z03', ('Поставь отметку напротив моря', 'нет'), (), 1.10, 160),
    Case('z04', ('Покажи общую схему', 'нет, не надо'), (), 1., 300),
    Case('z05', ('Оставь первый вариант', 'не второй'), (), .91, 0),
    Case('z06', ('Выбери проект для показа', 'нет, Team Red'), (), 1.09, 40),
    Case('z07', ('Покажи отчёт в Excel', 'нет, в Word'), (), 1., 120),
    Case('z08', ('Увеличь масштаб в браузере', 'только не в Edge'), (), .97, 240),
    Case('z09', ('Перейди на вкладку с письмами', 'нет, Slack'), (), 1.06, 0),
    Case('z10', ('Найди заметки про Linux', 'нет, про Mac'), (), .93, 300),
)
SETS = dict(portability=PORTABILITY, conversation=CONVERSATION, extra=EXTRA)
ALIASES = {'b17': 'b16', 'q24': 'q22', 'q25': 'q22'}
PADS = (0, 160, 320)
ORDERS = tuple(permutations(PADS))


def emit(event, **fields):
    print(json.dumps(dict(event=event, **fields), ensure_ascii=False), flush=True)


def synthesize(group):
    # Use the same seeded order as each independent acceptance harness,
    # including the clips that are replaced with a paired waveform later.
    import stimulus
    stimulus.CASES = SETS[group]
    samples = stimulus.build_audio()
    data = {key: (b64encode(pcm).decode('ascii'), first, end)
            for key, (pcm, first, end) in samples.items()}
    sys.stdout.buffer.write(json.dumps(data).encode('ascii'))


def stimuli():
    from next_child import keep_child_local
    seen = set()
    for group, cases in SETS.items():
        child = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', HERE, '--audio', group],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        job = None
        try:
            job = keep_child_local(child)
            data, _ = child.communicate(timeout=90)
            if child.returncode:
                raise RuntimeError('Piper failed on '+group)
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait(5)
            if job:
                job.Close()
        samples = json.loads(data)
        for case in cases:
            if case.key in ALIASES:
                continue
            encoded, first, end = samples[case.key]
            pcm = b64decode(encoded, validate=True)
            digest = sha256(pcm).hexdigest()
            if (not pcm or len(pcm) % PACKET or not 0 <= len(pcm)/32-end < 40
                    or not 0 < first <= end or digest in seen):
                raise RuntimeError('Unexpected waveform for '+case.key)
            seen.add(digest)
            yield case, pcm, first, end, digest


def negatives(tokens):
    # Literal token errors only. A matching sequence cannot establish intent.
    return [word for word in tokens if word in ('не', 'нет', 'ни', 'no', 'not')]


def score(reference, text):
    expected, got = words(reference), words(text)
    if not got:
        ending = 'empty'
    elif got[-1] == expected[-1]:
        ending = 'exact'
    elif got == expected[:len(got)]:
        ending = 'missing_suffix'
    elif expected[-1].startswith(got[-1]):
        ending = 'partial_last'
    else:
        ending = 'different'
    return dict(word_errors=edits(expected, got), ending=ending, tail_two=got[-2:] == expected[-2:],
                negatives=negatives(got), negative_error=negatives(got) != negatives(expected))


def punctuation(text):
    # Punctuation and its word position, independent of case and spaces.
    count, marks = 0, []
    for token in re.findall(r'[^\W_]+|[^\w\s]', text):
        if token.isalnum():
            count += 1
        else:
            marks.append((count, token))
    return marks


def replay(worker, pcm, pad):
    costs = []
    def report(event, data):
        costs.append(data['giga_ms'])
    with worker.decoding(Event(), report) as fresh:
        decoder = fresh()
        prefix = sha256()
        start = clock()
        for offset in range(0, len(pcm), PACKET):
            interim = decoder.feed(pcm[offset:offset+PACKET])
            state = (interim, decoder.lexical_samples, decoder.complete_chars)
            prefix.update(json.dumps(state).encode('ascii'))
        costs.clear()
        tail = clock()
        for _ in range(pad//40):
            decoder.feed(bytes(PACKET))
        flush = clock()
        text = decoder.feed(None)
        stop = clock()
        lexical = decoder.lexical_samples
    return dict(text=text, interim=interim, prefix=prefix.hexdigest(),
                lexical_past_end_ms=round(max(0, lexical-len(pcm)//2)/16, 2),
                ending_ms=round(1000*(stop-tail), 2), worker_ending_ms=round(sum(costs), 2),
                flush_only_ms=round(1000*(stop-flush), 2), total_ms=round(1000*(stop-start), 2))


def summarize(rows, pad):
    arm = {key: data[pad] for key, data in rows.items()}
    paired = [key for key, row in arm.items() if row['prefix'] == rows[key][0]['prefix']]
    def changes(metric):
        return [key for key in paired if metric(arm[key]) != metric(rows[key][0])]
    def matching(test):
        return [key for key, row in arm.items() if test(row)]
    errors = sum(r['word_errors'] for r in arm.values())
    changed = changes(lambda r: words(r['text']))
    marks = changes(lambda r: punctuation(r['text']))
    emit('summary', pad_ms=pad, clips=len(arm), unpaired=sorted(set(arm)-set(paired)),
         wer_pct=round(100*errors/sum(r['words'] for r in arm.values()), 2),
         word_errors=errors, exact=sum(not r['word_errors'] for r in arm.values()),
         last_word_errors=matching(lambda r: r['ending'] != 'exact'),
         possible_cuts=matching(lambda r: r['ending'] in ('empty', 'partial_last', 'missing_suffix')),
         last_two_errors=matching(lambda r: not r['tail_two']),
         negative_errors=matching(lambda r: r['negative_error']),
         lexical_past_end=matching(lambda r: r['lexical_past_end_ms'] > 0),
         words_changed=changed, punctuation_changed=marks,
         punctuation_only=[k for k in marks if k not in changed],
         negatives_changed=changes(lambda r: r['negatives']),
         ending_fixed=[k for k in paired if arm[k]['ending'] == 'exact' and rows[k][0]['ending'] != 'exact'],
         ending_lost=[k for k in paired if arm[k]['ending'] != 'exact' and rows[k][0]['ending'] == 'exact'],
         better=[k for k in paired if arm[k]['word_errors'] < rows[k][0]['word_errors']],
         worse=[k for k in paired if arm[k]['word_errors'] > rows[k][0]['word_errors']],
         ending_ms=stats([r['ending_ms'] for r in arm.values()]),
         paired_extra_ms=stats([round(arm[k]['ending_ms']-rows[k][0]['ending_ms'], 2) for k in paired]),
         worker_ending_ms=stats([r['worker_ending_ms'] for r in arm.values()]),
         flush_only_ms=stats([r['flush_only_ms'] for r in arm.values()]))


def trial():
    from next_giga import Worker
    started = clock()
    sources = [HERE, ROOT/'src/next_giga.py', BENCH/'acceptance/stimulus.py',
               BENCH/'portability/requests_blind.py', BENCH/'conversation/hidden.py']
    emit('begin', source={p.name: sha256(p.read_bytes()).hexdigest() for p in sources},
         decoder='DesktopDecoder INT8', packet_ms=40, unpaced=True, aliases=ALIASES)
    inputs = list(stimuli())
    emit('synthesized', clips=len(inputs), audio_ms=sum(end for _, _, _, end, _ in inputs),
         elapsed_s=round(clock()-started, 2))
    load = clock()
    rows = {}
    with closing(Worker(desktop=True)) as worker:
        emit('ready', load_s=round(clock()-load, 2))
        for idx, (case, pcm, first, end, digest) in enumerate(inputs):
            reference = ' '.join(case.phrase)
            order = ORDERS[idx % len(ORDERS)]
            current = rows[case.key] = {}
            for pad in order:
                run = replay(worker, pcm, pad)
                run.update(score(reference, run['text']), words=len(words(reference)))
                current[pad] = run
            emit('synthetic', key=case.key, reference=reference, gap_ms=case.gap, first_ms=first,
                 end_ms=end, packet_padding_ms=len(pcm)/32-end, pcm_sha256=digest, order=order,
                 expected_negatives=negatives(words(reference)), results=current)
    for pad in PADS:
        summarize(rows, pad)
    emit('completed', elapsed_s=round(clock()-started, 2))


def check():
    from contextlib import redirect_stdout
    from io import StringIO

    cases = {case.key: case for group in SETS.values() for case in group}
    for key, source in ALIASES.items():
        assert cases[key].phrase == cases[source].phrase and cases[key].speed == cases[source].speed
    assert score('только не эту', 'Только НЕ эту!')['word_errors'] == 0
    assert score('только не эту', 'только эту')['negative_error']
    assert score('нет, правую', 'нет, прав')['ending'] == 'partial_last'
    assert score('нет, правую', 'нет')['ending'] == 'missing_suffix'
    assert punctuation('Нет. Правую') != punctuation('Нет правую.')

    class Inert:
        lexical_samples = complete_chars = 0
        @contextmanager
        def decoding(self, done, report):
            self.received = []
            yield lambda: self
        def feed(self, pcm):
            self.received.append(pcm)
            return 'test'
    fake = Inert()
    packet = b'x'*PACKET
    results = {}
    for pad in PADS:
        run = replay(fake, packet*2, pad)
        assert fake.received == [packet, packet]+[bytes(PACKET)]*(pad//40)+[None]
        text = 'нет, правую' if pad else 'нет, прав'
        run.update(score('нет, правую', text), text=text, words=2)
        results[pad] = run
    stream = StringIO()
    with redirect_stdout(stream):
        summarize({'sample': results}, 160)
    assert json.loads(stream.getvalue())['ending_fixed'] == ['sample']
    emit('checked', cases=len(cases), unique=len(cases)-len(ALIASES), models=False)


if __name__ == '__main__':
    sys.addaudithook(offline)
    if sys.argv[1:] == ['--check']:
        check()
    elif sys.argv[1:] == ['--trial']:
        trial()
    elif len(sys.argv) == 3 and sys.argv[1] == '--audio' and sys.argv[2] in SETS:
        synthesize(sys.argv[2])
    else:
        raise SystemExit(__doc__)
