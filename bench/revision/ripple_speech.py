"""Replay published Ripple speech on the installed 0.2.27 recognizer.

Run with installed .local/py/python.exe -I -B -X utf8 and --run.
The accelerated pump is not a real-time test. The second pass maps the
archived release to publications only if the entire speech trace agrees.
No desktop entry point, microphone, input, planner or model other than
the original synthetic voices and the installed speech worker.
"""
import argparse
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import perf_counter_ns
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RIPPLE = HERE.parent/'ripple_holdout'
LANTERN = HERE.parent/'lantern_holdout'
TRIAL = RIPPLE/'evidence/trial'
APP = Path(sys.executable).resolve().parents[2]
SEAL = 'df67cd9949306d9474175b831133155883ed0d10031cfa9921c630c6e14a4008'
MANIFEST = '18566e30b581b4647cd5bc25841c5eeba5ab788deedc0f77800a4d613675ef6a'
FRAME = 1280


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def pinned(path, expected, *, normalize=False):
    data = path.read_bytes()
    if normalize:
        data = data.replace(b'\r\n', b'\n')
    require(sha256(data).hexdigest() == expected, 'Unexpected file: '+path.name)
    return data


def archive():
    seal = json.loads(pinned(RIPPLE/'seal.json', SEAL))
    for base, files in ((ROOT, seal['shared']), (RIPPLE, seal['study'])):
        for name, digest in files.items():
            pinned(base/name, digest)
    meta = json.loads(pinned(TRIAL/'manifest.json', MANIFEST))
    require(meta['complete'] and meta['reservation'] == SEAL and not meta['probe']
            and meta['subject']['version'] == '0.2.27', 'Wrong trial')
    pinned(RIPPLE/'audio.json', meta['bank'])
    ledger = pinned(TRIAL/'receipts.jsonl', meta['sha256'])
    rows = list(map(json.loads, ledger.splitlines()))
    require([r['key'] for r in rows] == meta['keys'] and len(rows) == 20, 'Incomplete trial')
    return meta, rows


def render(rows):
    sys.path[:0] = [str(RIPPLE), str(LANTERN)]
    try:
        import bank
        from design import Study
        from audit import words
    finally:
        del sys.path[:2]
    require(bank.HERE == RIPPLE and bank.sound.ROOT == ROOT, 'Wrong synthetic renderer')
    suite = Study()
    # The published verification mode recomputes every attempted take,
    # including rejected seeds, hashes the unpadded wave and pads to 40 ms.
    clips, metadata = bank.make(suite, SEAL, None, False)
    require(metadata == bank.audit(suite, SEAL) == json.loads((TRIAL/'sound.json').read_bytes())
            and list(suite.TASKS) == [r['key'] for r in rows], 'Changed waveform bank')
    for row in rows:
        key = row['key']
        pcm, end, _ = clips[key]
        require(metadata[key] == row['clip'] and len(pcm) % FRAME == 0
                and sha256(pcm).hexdigest() == row['clip']['sha256']
                and end == row['clip']['duration_ms'], 'PCM mismatch: '+key)
        if row.get('kind') != 'dependency':
            require(row['full_audio'] and row['frames'] == [len(pcm)//FRAME]*3
                    and row['pcm_sha256'] == row['clip']['sha256'] and row['speech_end'] == end
                    and len(row['releases']) == 1, 'Incomplete receipt: '+key)
    return clips, suite.TASKS, words


class Listener:
    """Run Session._listen synchronously. Instrument the actual final window."""

    def __init__(self, worker):
        self.worker = worker
        self.sha = sha256()
        self.frame = 0
        self.padding = []
        self.events = []
        self.finishing = False
        self.finish_ns = None
        self.stream = None

    @contextmanager
    def decoding(self, done, report):
        with self.worker.decoding(done, report) as create:
            def fresh():
                require(self.stream is None, 'Unexpected extra utterance')
                stream = self.stream = create()
                request, finish = stream.request, stream.finish_window

                def observed(size, data=b''):
                    if size > 0 and not self.finishing:
                        self.sha.update(data)
                        self.frame += 1
                    started = perf_counter_ns()
                    text = request(size, data)
                    elapsed = perf_counter_ns()-started
                    if size > 0 and self.finishing:
                        self.padding.append(dict(text=text, complete_chars=stream.complete_chars,
                                                 lexical_samples=stream.lexical_samples, ns=elapsed))
                    return text

                def window():
                    self.finishing = True
                    start = perf_counter_ns()
                    try:
                        return finish()
                    finally:
                        self.finish_ns = perf_counter_ns()-start
                        self.finishing = False

                stream.request = observed
                stream.finish_window = window
                return stream

            yield fresh

    def listen(self, api, pcm):
        s = api.Session(None, self, None)
        get, publish = s.frames.get, s._publish
        blocks = iter(pcm[i:i+FRAME] for i in range(0, len(pcm), FRAME))

        def pull(timeout=None):
            # One synthetic packet at a time through the ordinary capture
            # boundary. Only the acoustic clock advances at the 40 ms rate.
            block = next(blocks, None)
            if block is None:
                s.release()
            else:
                s.feed(block)
            return get(timeout=0)

        def capture(raw, sealed, epoch, formed, *, refinement, padding):
            before = s.speech
            publish(raw, sealed, epoch, formed, refinement=refinement, padding=padding)
            if before != s.speech:
                self.events.append(dict(raw=raw, frame=self.frame, sealed=sealed, epoch=epoch,
                                        formed=formed, refinement=refinement, padding=padding,
                                        words=s.speech.words, complete_chars=self.stream.complete_chars,
                                        lexical_samples=self.stream.lexical_samples))

        s.frames.get, s._publish = pull, capture
        with patch.object(api, 'clock', lambda: s.start_time+(self.frame+1)*.040):
            s._listen()
        require(s.flushed.is_set() and not s.done.is_set() and not s.audio_fault
                and s.captured_samples == s._decoded_samples == len(pcm)//2
                and self.sha.digest() == sha256(pcm).digest(), 'Incomplete accelerated decode')
        require(self.events and sum(e['sealed'] for e in self.events) == 1 and self.events[-1]['sealed']
                and tuple(r['text'] for r in self.padding) == self.events[-1]['padding'],
                'Unexpected seal or padding')
        self.capture_epoch = s.epoch
        return s.speech


def comparison(api, text, complete_chars, primary):
    """Character boundaries are decoder observations, not inferred word timings."""
    left, right = api.lexical(text), api.lexical(primary)
    formed = text[:complete_chars]
    letters = lambda s: re.findall(r'[^\W\d_]+', s.casefold().replace('ё', 'е'))
    a, b = letters(text), letters(primary)
    before, after = text.strip().casefold(), primary.strip().casefold()
    changed = [i for i, word in enumerate(left)
               if api.freeze(word) and (i >= len(right) or word != right[i])]
    return dict(last_word=left[-1] if left else '', completed_text=formed,
                last_complete=bool(left and api.lexical(formed) == left),
                lost=api.lost_constraint(text, primary),
                lost_complete=api.lost_constraint(formed, primary),
                lost_indices=changed, lost_words=[left[i] for i in changed],
                last_group_diff=bool(a and b and a[:-1] == b[:-1] and a[-1] != b[-1]),
                last_letters=[a[-1] if a else '', b[-1] if b else ''],
                last_word_diff=bool(left and right and left[:-1] == right[:-1] and left[-1] != right[-1]),
                guard_grows=bool(left and api.freeze(left[-1]) and after.startswith(before)
                                 and after[len(before):len(before)+1].isalpha()))


def replay(api, events, release):
    """Replay only the decoder publications, never the test's reference words."""
    s = api.Session(None, None, None)
    changes, losses = [], []
    for i, event in enumerate(events):
        if i == release:
            s.release()
        old = s.speech
        raw = event['raw']
        if i and s.released.is_set() and not old.sealed and api.lost_constraint(old.words, raw):
            losses.append(dict(index=i, sealed=event['sealed'], before=old.words, after=raw.strip(),
                               formed=old.formed, **comparison(api, old.words, old.formed, raw)))
        s._publish(raw, event['sealed'], event['epoch'], event['formed'],
                   refinement=event['refinement'], padding=event['padding'])
        if s.speech != old:
            changes.append([s.speech.words, s.speech.sealed])
    return s.speech, changes, losses


def diagnose(api, worker, row, pcm, task, words):
    run = Listener(worker)
    immediate = run.listen(api, pcm)
    events = run.events
    original = [(ms, value) for ms, event, value in row['events'] if event == 'speech']
    archived = [value for _, value in original]
    actual = [[e['words'], e['sealed']] for e in events]
    # The ledger records the release callback, not the precise in-thread flag
    # read. Compare both the reported boundary and no live drain on release.
    onset, = row['releases']
    cut = next(i for i, (ms, _) in enumerate(original) if ms >= onset)
    exact = actual == archived
    state, updates, losses = replay(api, events, cut if exact else len(events)-1)
    final = events[-1]
    primary, refinement = final['raw'].strip(), final['refinement']
    conflict = refinement is not None and api.reconcile(primary, refinement)[1]
    padding = [dict(index=i, **p, **comparison(api, p['text'], p['complete_chars'], primary))
               for i, p in enumerate(run.padding)]
    last = events[-2] if len(events) > 1 else None
    last_live = comparison(api, last['words'], last['formed'], primary) if last else None
    review = None
    if refinement is not None:
        review = dict(refinement_to_primary=comparison(api, refinement, len(refinement), primary),
                      primary_to_refinement=comparison(api, primary, len(primary), refinement),
                      primary_frozen=api.freeze(primary), refinement_frozen=api.freeze(refinement),
                      question_lost='?' in primary and '?' not in refinement,
                      lexical_difference=api.lexical(primary) != api.lexical(refinement))
    # Several checks may independently suffice. _publish short circuits,
    # so show the first transition to lost_guard separately.
    sources = []
    if any(not p['sealed'] for p in losses):
        sources.append('drain')
    if conflict:
        sources.append('reconcile')
    if any(p['lost'] for p in padding):
        sources.append('padding')
    if any(p['sealed'] for p in losses):
        sources.append('last_live')
    require(state.lost_guard == bool(sources), 'Unexplained speech veto')
    matches = exact and updates == archived
    return dict(key=row['key'], pcm_sha256=run.sha.hexdigest(), frames=run.frame,
                expected=task['words'], positive=bool(task['route']), trial_ok=row['ok'],
                trial_message=row['message'], trial_final=archived[-1][0], trial_release_ms=onset,
                trace_match=matches, final_match=state.words == archived[-1][0],
                reference_match=words(state.words) == words(task['words']),
                mismatch=None if matches else dict(actual=actual, replay=updates, archived=archived),
                live_drain_count=len(original)-1-cut, lost_without_drain=immediate.lost_guard,
                live=[dict(ms=original[i][0] if exact else None, **e) for i, e in enumerate(events[:-1])],
                finish_window_ns=run.finish_ns, padding_text=padding, last_live=last_live,
                primary=primary, refinement=refinement, refinement_comparison=review,
                capture_epoch=run.capture_epoch, epoch_match=state.epoch == run.capture_epoch,
                final_lexical_samples=final['lexical_samples'], final_complete_chars=final['complete_chars'],
                reconcile_conflict=conflict, losses=losses, veto_sources=sources,
                first_veto=sources[0] if sources else None, final=asdict(state))


def check_subject(guard, meta):
    require(guard.digest(APP/'bin/Imperio.exe') == meta['subject']['host']
            and all(guard.digest(APP/'src'/name) == digest for name, digest in meta['source'].items()),
            'Install the identical 0.2.27 subject')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', required=True)
    parser.parse_args()
    installed = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio'
    require(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode
            and APP == installed and Path(sys.executable).resolve() == APP/'.local/py/python.exe'
            and all(Path(p).resolve().is_relative_to(APP) for p in sys.path),
            'Use installed .local/py/python.exe -I -B -X utf8')
    pinned(ROOT/'packaging/weights.json', 'b1c6897dd57cec88bb0ef39432b57cbfa85d0f28821bddcdaacbedf639e8fbdc',
           normalize=True)
    pinned(HERE/'quiet_turn.py', 'd261e96c8f92385dfa34886935b09a7e1282ffe82c08579b2fbe3baa9adc69c2',
           normalize=True)
    sys.path.insert(0, str(HERE))
    try:
        import quiet_turn as guard
    finally:
        sys.path.pop(0)
    require(guard.ROOT == ROOT and guard.APP == APP, 'Wrong runtime guard')
    meta, rows = archive()
    with guard.exclusive():
        guard.idle()
        check_subject(guard, meta)
        guard.inventory(meta)
        clips, tasks, words = render(rows)
        guard.idle()
        import desk_session as api
        import next_giga
        require(all(Path(module.__file__).resolve() == APP/'src'/(module.__name__+'.py')
                    for module in (api, next_giga)), 'Wrong listener or worker')
        records, dependencies = [], []
        worker = next_giga.Worker(desktop=True)
        try:
            for row in rows:
                guard.idle()
                key = row['key']
                if row.get('kind') == 'dependency':
                    dependencies.append(key)
                    guard.emit('dependency', key=key, pcm_sha256=row['clip']['sha256'])
                    continue
                info = diagnose(api, worker, row, clips[key][0], tasks[key], words)
                guard.emit('gesture', **info)
                records.append(info)
        finally:
            worker.close()
            require(worker.proc.poll() is not None, 'Speech worker still running')
        guard.idle()
        check_subject(guard, meta)
        guard.emit('closed', worker=True, unchanged=True)

    def keys(group):
        return [r['key'] for r in group]

    mismatch = keys(r for r in records if not r['trace_match'])
    correct = [r for r in records if r['trace_match'] and r['reference_match']]
    refused = [r for r in correct if r['positive'] and not r['trial_ok']]
    frames = sum(r['frames'] for r in records)
    guard.emit('summary', presented=len(records), frames=frames, dependencies=dependencies,
               trace_mismatch=mismatch, matched_reference=keys(correct),
               replay_veto=keys(r for r in records if r['trace_match'] and r['veto_sources']),
               matched_positive_failure=keys(refused),
               epoch_mismatch=keys(r for r in records if not r['epoch_match']),
               veto_before_model=keys(r for r in refused if r['epoch_match'] and r['veto_sources']),
               clear_before_model=keys(r for r in refused if r['epoch_match'] and not r['veto_sources']))
    require(not mismatch and len(records) == 17 and frames == 1715 and len(correct) == 11,
            'Replay differs from the published trial')


if __name__ == '__main__':
    main()
