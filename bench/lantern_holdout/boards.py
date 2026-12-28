"""Fixture-local approval simulation and independent state receipts."""
import json
import os
from pathlib import Path
import re
import subprocess
import time


def approvals(board):
    names = {f'{verb} «{label}»' for verb in ('Включить', 'Выключить', 'Переключить')
             for label in board['checks'].values()}
    names.update(f'Выбрать «{label}»' for label in board['choices'].values())
    names.update(f'Нажать «{board[k]}»' for k in ('open', 'close'))
    return names


def tokens(text):
    return re.findall(r'[^\W_]+', (text or '').lower().replace('ё', 'е'))


def bind(h):
    c, U = h.c, h.c.U

    class Preview(c.Fixture):
        kind, fact = 'q', None

        def __init__(self, path, seed, board):
            self.board = board
            self.hwnd = self.proc = self.job = None
            self.original = c.user.GetForegroundWindow()
            self.log = path/'preview.jsonl'
            env = {k: v for k, v in os.environ.items() if k.upper() in (
                'SYSTEMROOT', 'WINDIR', 'NUMBER_OF_PROCESSORS', 'PROCESSOR_ARCHITECTURE', 'COMSPEC')}
            for name in ('APPDATA', 'LOCALAPPDATA', 'TEMP', 'TMP', 'USERPROFILE'):
                (path/name).mkdir()
                env[name] = str(path/name)
            env['PATH'] = str(Path(env['SYSTEMROOT'])/'System32')
            self.proc = subprocess.Popen([h.APP/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                    Path(__file__).with_name('preview.py'), '--preview', self.log, str(seed)],
                    env=env, cwd=path, creationflags=subprocess.CREATE_NO_WINDOW,
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.pid = self.proc.pid
            try:
                self.job = c.keep_child_local(self.proc)
                self.proc.stdin.write(json.dumps(board).encode())
                self.proc.stdin.close()
                self.setup()
                initial = self.observe()
                self.prepared = (initial['checked'] == sorted(board['on'])
                                 and initial['route'] == board['selected']
                                 and initial['legend'] == board['expanded'] and initial['uia'])
            except BaseException:
                self.close()
                raise

        def visible(self, row):
            view = c.View(self.hwnd)
            if not self.focused() or view.pid != self.pid or not view.valid():
                return False
            root = view.api.ElementFromHandle(self.hwnd)
            if not root or root.CurrentIsPassword:
                return False
            elements = root.FindAllBuildCache(U.TreeScope_Descendants,
                                             view.api.CreateTrueCondition(), view.cache)
            expected = {*self.board['checks'].values(), self.board['heading'],
                        self.board['close' if row['legend'] else 'open'],
                        self.board['choices'][row['route']]}
            if row['legend']:
                expected.update(self.board['choices'].values())
            if not self.focused() or not 1 <= elements.Length <= 150:
                return False
            for i in range(elements.Length):
                item = elements.GetElement(i)
                if not self.focused() or item.CachedIsPassword:
                    return False
                if not item.CachedIsOffscreen:
                    expected.discard(item.CurrentName)
            return bool(not expected and self.focused() and view.valid())

        def observe(self):
            deadline = time.monotonic()+2
            while time.monotonic() < deadline and self.focused():
                row = super().observe()
                if (row['pid'] == self.pid and row['hwnd'] == self.hwnd
                        and row['label'] and row['active'] and row['visible']
                        and 0 <= time.perf_counter_ns()-row['t'] <= 450_000_000):
                    try:
                        if self.visible(row):
                            return dict(row, uia=True)
                    except Exception:
                        pass
                time.sleep(.075)
            raise RuntimeError('No fresh board evidence')

    class Record(h.Record):
        def _monitor(self, session):
            allowed = approvals(self.target.board)
            last = None
            while not self.stop.is_set():
                if not self.target.focused():
                    self.lost = True
                    session.cancel()
                    return
                prompt = session.prompt
                if prompt and prompt is not last:
                    last = prompt
                    app, message, send = prompt
                    # Authorize only inert named controls, independently of
                    # the expected route. A wrong choice fails the task.
                    accepted = bool(app == session.window.app and message in allowed
                                    and self.target.focused())
                    self.reviews.append((self.now(), message if accepted else 'refused', accepted))
                    if not accepted:
                        self.blocked.append('Unknown board approval')
                    send(accepted)
                self.stop.wait(.014)

        def result(self, outcome, message, timed_out):
            row = c.Record.result(self, outcome, message, timed_out)
            if row.get('kind') == 'scope':
                return row
            steps = self.case.transitions
            count = len(steps)
            if not count:
                finals = [text for _, name, (text, sealed) in (
                    e for e in row['events'] if e[1] == 'speech') if sealed]
                row['speech_equal'] = bool(finals and tokens(finals[-1]) == tokens(self.case.phrase[0]))
                row['ok'] &= bool(row['speech_equal'] and not self.pending_answers)
            expected = [(False, 1)] if self.case.key in h.HOLD else [(True, 0), (False, 1)]
            gesture = bool(len(self.chord) == 2 and self.chord[0][1:] == (True, True)
                           and self.chord[1][1:] == (False, False) and self.between == expected
                           and self.release is not None and len(self.releases) == 1
                           and self.releases[0] >= self.release >= row['speech_end'])
            row.update(gesture_ok=gesture, chord=self.chord, releases=self.releases,
                       release_ms=self.release, between=self.between, initial_source=self.target.prepared,
                       attempted=self.attempted, attempt_count=self.attempt_count,
                       execution_entries=self.executions, answer_samples=self.pending_answers,
                       answer_source=self.had_answer, retired_ms=self.retired)
            row['ok'] &= bool(row['before']['uia'] and row['after']['uia'] and gesture
                              and self.target.prepared and not self.had_answer
                              and count == len(self.executions) == len(self.attempted) == len(self.reviews)
                              == len(row['sent']) == self.attempt_count
                              and all(allowed for _, _, allowed in self.reviews)
                              and all(p['active'] and p['visible'] and p['label'] and
                                      p['hwnd'] == self.target.hwnd and p['pid'] == self.target.pid
                                      for p in row['independent']))
            return row

    return Preview, Record
