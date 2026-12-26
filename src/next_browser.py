"""Disposable Chrome window. The only transport is two inherited, anonymous pipes."""
from dataclasses import dataclass
import json
import msvcrt
import os
from pathlib import Path
from queue import Queue
import re
import subprocess
import tempfile
import threading
import time

import pywin32_bootstrap
import win32gui

from focus import foreground, owner


@dataclass(frozen=True)
class Snapshot:
    selected: str
    tabs: tuple[str, ...]
    y: int
    previous: str | None


@dataclass(frozen=True)
class Oracle:
    selected: int
    count: int
    percent: float | None
    y: int | None


class ScopeError(RuntimeError):
    """The browser state no longer authorizes the operation."""


class _Pipe:
    """One serialized CDP client. Never advertise or accept a debugging socket."""

    def __init__(self, profile, page):
        read, self._send = os.pipe()
        receive, write = os.pipe()
        try:
            handles = [msvcrt.get_osfhandle(fd) for fd in (read, write)]
            startup = subprocess.STARTUPINFO()
            startup.lpAttributeList = {'handle_list': handles}
            for h in handles:
                os.set_handle_inheritable(h, True)
            self.proc = subprocess.Popen([
                Path(os.environ['ProgramFiles']) / 'Google/Chrome/Application/chrome.exe',
                '--user-data-dir=' + profile,
                '--remote-debugging-pipe', '--remote-debugging-io-pipes=%d,%d' % tuple(handles),
                '--disable-background-networking', '--disable-sync', '--disable-component-update',
                '--no-first-run', '--no-default-browser-check', '--disable-default-apps',
                '--disable-extensions', '--disable-background-mode', '--disable-quic',
                '--force-renderer-accessibility',
                '--disable-features=Translate,TranslateUI,MediaRouter,DialMediaRouteProvider,OptimizationHints',
                '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:1',
                '--proxy-bypass-list=<-loopback>', '--start-maximized', page,
            ], startupinfo=startup, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except BaseException:
            os.close(self._send)
            os.close(receive)
            raise
        finally:
            os.close(read)
            os.close(write)
        self._counter = 0
        self._messages = Queue()
        threading.Thread(target=self._read, args=(receive,), daemon=True).start()

    def _read(self, fd):
        buffer = b''
        try:
            while data := os.read(fd, 65536):
                *frames, buffer = (buffer + data).split(b'\0')
                for frame in frames:
                    obj = json.loads(frame)
                    if 'id' in obj:
                        self._messages.put(obj)
                if len(buffer) > 1024 * 1024:
                    break
        except (OSError, ValueError):
            pass
        finally:
            os.close(fd)
            self._messages.put(None)

    def call(self, method, params=None, session=None, valid=None):
        self._counter += 1
        request = dict(id=self._counter, method=method, params=params or {})
        if session:
            request['sessionId'] = session
        payload = json.dumps(request).encode() + b'\0'
        if valid and not valid():
            raise ScopeError('Interrupted')
        if os.write(self._send, payload) != len(payload):
            raise OSError('Incomplete browser request')
        reply = self._messages.get(timeout=8 if self._counter == 1 else 2)
        if not reply or reply.get('id') != self._counter or 'error' in reply:
            raise ScopeError('Browser refused ' + method)
        return reply['result']

    def close(self):
        if self.proc.poll() is None:
            try:
                self.call('Browser.close')
            except Exception:
                pass  # A browser closing its pipe may not send the reply.
        os.close(self._send)
        try:
            self.proc.wait(4)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait()


class Browser:
    """Expose three operations only, bound to one window and its original documents."""

    def __init__(self):
        self._lock = threading.RLock()
        self._profile = tempfile.TemporaryDirectory(prefix='ImperioNext-', ignore_cleanup_errors=True)
        self._pipe = None
        self._pages = {}
        self._selected = self._previous = None
        self.hwnd = 0
        try:
            page = Path(__file__).with_name('next_page.html').resolve(strict=True).as_uri()
            first = win32gui.GetForegroundWindow()
            self._pipe = _Pipe(self._profile.name, page)
            self.pid = self._pipe.proc.pid
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                targets = self._targets()
                windows = []

                def collect(h, _):
                    if (owner(h) == self.pid and win32gui.IsWindowVisible(h)
                            and win32gui.GetClassName(h) == 'Chrome_WidgetWin_1'):
                        windows.append(h)

                win32gui.EnumWindows(collect, None)
                if len(windows) == 1 and list(targets.values()) == [page]:
                    self.hwnd = windows[0]
                    break
                time.sleep(.05)
            if not self.hwnd:
                raise ScopeError('No isolated browser window')
            self._attach(next(iter(targets)), page)
            # An inert background tab makes the last visited tab distinct from the left neighbor.
            background = self._pipe.call('Target.createTarget', dict(url='about:blank', background=True))
            self._attach(background['targetId'], 'about:blank')
            if not self.focused() and win32gui.GetForegroundWindow() == first:
                from perception import View
                view = View(self.hwnd)
                if win32gui.GetForegroundWindow() == first:
                    view.api.ElementFromHandle(self.hwnd).SetFocus()
            while time.monotonic() < deadline:
                try:
                    if self.focused() and self.observe().selected == next(iter(targets)):
                        return
                except ScopeError:
                    pass  # The foreground and document focus settle separately.
                time.sleep(.05)
            raise ScopeError('Browser did not acquire focus')
        except BaseException:
            self.close()
            raise

    def _targets(self):
        items = self._pipe.call('Target.getTargets')['targetInfos']
        return {t['targetId']: t['url'] for t in items if t['type'] == 'page'}

    def _attach(self, target, url):
        call = self._pipe.call
        window = call('Browser.getWindowForTarget', dict(targetId=target))['windowId']
        if self._pages and window != self._window:
            raise ScopeError('Unexpected browser window')
        self._window = window
        session = call('Target.attachToTarget', dict(targetId=target, flatten=True))['sessionId']
        deadline = time.monotonic() + 2
        while True:
            frame = call('Page.getFrameTree', session=session)['frameTree']['frame']
            if frame['url'] == url or time.monotonic() >= deadline:
                break
            time.sleep(.04)
        if frame['url'] != url:
            raise ScopeError('Unexpected document')
        context = call('Page.createIsolatedWorld', dict(frameId=frame['id']), session)
        self._pages[target] = (url, session, context['executionContextId'])

    def _read(self, target, expression, valid=None):
        _, session, context = self._pages[target]
        result = self._pipe.call('Runtime.evaluate',
                                 dict(expression=expression, contextId=context, returnByValue=True),
                                 session, valid)
        if 'exceptionDetails' in result or 'value' not in result['result']:
            raise ScopeError('Document unavailable')
        return result['result']['value']

    def alive(self):
        return bool(self._pipe and self._pipe.proc.poll() is None and owner(self.hwnd) == self.pid)

    def focused(self):
        return self.alive() and foreground(self.hwnd, self.pid)

    def observe(self):
        with self._lock:
            if not self.focused():
                raise ScopeError('Focus changed')
            if self._targets() != {t: p[0] for t, p in self._pages.items()}:
                raise ScopeError('Unexpected tab or navigation')
            active = []
            for target in self._pages:
                state = self._read(target, """document.hidden ? null : [
                    document.hasFocus() && document.activeElement === document.body &&
                    !document.querySelector('input, textarea, iframe, [contenteditable]'),
                    Math.round(window.scrollY)]""")
                if state is not None:
                    active.append((target, *state))
            if len(active) != 1 or not active[0][1] or not self.focused():
                raise ScopeError('Ambiguous or protected target')
            target, _, y = active[0]
            if target != self._selected:
                self._previous, self._selected = self._selected, target
            return Snapshot(target, tuple(self._pages), y, self._previous)

    def perform(self, op, delta, before, valid):
        with self._lock:
            def guard():
                return valid() and self.focused()

            if not guard() or self.observe() != before:
                raise ScopeError('Stale action')
            expected = before.selected
            if op == 'new' and len(before.tabs) < 10:
                created = self._pipe.call('Target.createTarget', dict(url='about:blank'), valid=guard)
                expected = created['targetId']
                self._attach(expected, 'about:blank')
            elif op == 'previous' and before.previous in before.tabs:
                expected = before.previous
                self._pipe.call('Target.activateTarget', dict(targetId=expected), valid=guard)
            elif op == 'scroll' and type(delta) is int and 0 < abs(delta) <= 1024:
                moved = self._read(expected, f"""(() => {{
                    if (!document.hasFocus() || document.activeElement !== document.body ||
                        Math.round(window.scrollY) !== {before.y}) return false;
                    window.scrollBy({{top: {delta}, behavior: 'instant'}});
                    return true;
                }})()""", guard)
                if not moved:
                    raise ScopeError('Scroll target changed')
            else:
                raise ScopeError('Unavailable operation')
            deadline = time.monotonic() + .85
            while True:
                try:
                    after = self.observe()
                    if after.selected == expected or op == 'scroll':
                        break
                except ScopeError:
                    if not self.focused() or op == 'scroll':
                        raise
                if time.monotonic() >= deadline:
                    raise ScopeError('Target did not settle')
                time.sleep(.02)
            if (after.selected != expected or len(after.tabs) != len(before.tabs) + (op == 'new')
                    or (op != 'scroll' and after.previous != before.selected)
                    or (op == 'scroll' and (after.y - before.y) * delta <= 0)):
                raise ScopeError('Effect unverified')
            return after

    def oracle(self):
        """Synthetic checks only. Read Chrome's own tab strip and document over UIA."""
        from perception import View, U
        if not self.focused():
            raise ScopeError('Focus changed')
        view = View(self.hwnd)
        api = view.api
        root = api.ElementFromHandle(self.hwnd)
        condition = api.CreateOrCondition(*[
            api.CreatePropertyCondition(U.UIA_ControlTypePropertyId, role)
            for role in (U.UIA_TabItemControlTypeId, U.UIA_DocumentControlTypeId)])
        rows = root.FindAllBuildCache(U.TreeScope_Descendants, condition, view.cache)
        tabs, docs = [], []
        for i in range(rows.Length):
            row = rows.GetElement(i)
            if row.CachedIsOffscreen:
                continue
            if row.CachedControlType == U.UIA_TabItemControlTypeId:
                box = row.CachedBoundingRectangle
                if box.right > box.left and box.bottom > box.top:
                    tabs.append(((box.left, box.top, box.right, box.bottom),
                                 bool(row.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId))))
            elif (row.GetCachedPropertyValue(U.UIA_ScrollVerticallyScrollablePropertyId)
                  and not row.CachedIsPassword and (row.CurrentName or '').startswith('Imperio')):
                docs.append(row.GetCachedPropertyValue(U.UIA_ScrollVerticalScrollPercentPropertyId))
        # A Chrome provider can expose one physical tab through two paths.
        # Collapse only identical screen rectangles with the same state.
        # Ignore tab-like controls in browser bubbles below the tab strip.
        top = min((rect[1] for rect, _ in tabs), default=0)
        tabs = sorted({item for item in tabs if abs(item[0][1] - top) <= 5})
        selected = [i for i, (_, chosen) in enumerate(tabs) if chosen]
        if len(selected) != 1 or not self.focused():
            raise ScopeError(f'Inconclusive independent check: {len(tabs)} tabs, '
                             f'{len(selected)} selected, {len(docs)} scrollable documents: {tabs}')
        title = re.match(r'Imperio · (\d+)', win32gui.GetWindowText(self.hwnd))
        return Oracle(selected[0], len(tabs), docs[0] if len(docs)==1 else None, int(title[1]) if title else None)

    def close(self):
        with self._lock:
            if self._pipe:
                self._pipe.close()
                self._pipe = None
            self._profile.cleanup()
