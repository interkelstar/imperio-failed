"""One disposable browser, an observed document and reversible navigation."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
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
from next_child import keep_child_local

LANDMARKS = ('heading', 'passage')


@dataclass(frozen=True)
class Element:
    id: str
    role: str
    name: str
    visible: bool
    enabled: bool
    top: int
    bottom: int
    left: int
    right: int
    state: str


@dataclass(frozen=True)
class Snapshot:
    selected: str
    tabs: tuple[str, ...]
    y: int
    previous: str | None
    titles: tuple[str, ...]
    max_y: int
    viewport: int
    elements: tuple[Element, ...]
    version: str


@dataclass(frozen=True)
class Oracle:
    selected: int
    count: int
    percent: float | None
    y: int | None
    max_y: int | None
    visible: tuple[str, ...]


class ScopeError(RuntimeError):
    """The browser state no longer authorizes the operation."""


class StripUnavailable(ScopeError):
    """UIA could not supply a complete tab strip for this observation."""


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
        try:
            self._job = keep_child_local(self.proc)
            self._counter = 0
            self._messages = Queue()
            self._reader = threading.Thread(target=self._read, args=(receive,),
                                            name='Next browser pipe', daemon=True)
            self._reader.start()
        except BaseException:
            os.close(self._send)
            os.close(receive)
            if self.proc.poll() is None:
                self.proc.terminate()
            self.proc.wait()
            if hasattr(self, '_job'):
                self._job.Close()
            raise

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
        finally:
            self._job.Close()
            self._reader.join(2)
            if self._reader.is_alive():
                raise TimeoutError('Browser pipe did not close')


# Fixed provider code in an isolated JS world. Only a typed operation and
# already revalidated scene data can cross the dispatch boundary as arguments.
_DOCUMENT = r"""function(op, argument, before) {
    if (document.hidden) return null;
    const body = document.body, root = document.scrollingElement;
    if (!body || !root || !document.hasFocus() || document.activeElement !== body ||
        document.querySelector('input,textarea,iframe,[contenteditable],[role=textbox]')) return false;
    const height = innerHeight, width = innerWidth, y = Math.round(scrollY);
    const maxY = Math.max(0, root.scrollHeight - root.clientHeight);
    const ids = globalThis.__imperioIds ??= {map: new WeakMap(), serial: 0};
    const headings = 'h1,h2,h3,h4,h5,h6,[role=heading]';
    const controls = 'button,a[href],summary,[role=link],[role=button],[role=tab],' +
        '[role=checkbox],[role=switch],[role=menuitem]';
    const prose = 'p,li,blockquote,dd,td,div,article,section,main,aside,[role=paragraph]';
    const candidates = [headings, controls, prose].join(',');
    const hidden = '[inert],[hidden],[aria-hidden=true]';
    const nodes = document.querySelectorAll(candidates);
    if (nodes.length > 1024) return false;
    let elements = [];
    for (const node of nodes) {
        if (node.closest(hidden)) continue;
        const passage = !node.matches(headings + ',' + controls);
        // Use the rendered text of leaf blocks. Never turn an accessible
        // label, nested widget or hidden descendant into evidence of an answer.
        if (passage && (node.closest(controls + ',' + headings) ||
            node.querySelector(candidates + ',' + hidden + ',[tabindex],output') ||
            node.hasAttribute('tabindex') || !node.matches(':not([role]),[role=paragraph]'))) continue;
        const b = node.getBoundingClientRect();
        if (b.height <= 0 || b.width <= 0 || b.left >= width || b.right <= 0 ||
            !node.checkVisibility({opacityProperty:true,visibilityProperty:true})) continue;
        const role = passage ? 'passage' : (node.getAttribute('role') ||
            (/^H[1-6]$/.test(node.tagName) ? 'heading' : node.tagName === 'A' ? 'link' : 'button'));
        if (!passage && role === 'passage') continue;
        const centerX = (Math.max(0, b.left) + Math.min(width, b.right)) / 2;
        const centerY = (b.top + b.bottom) / 2;
        const exposed = at => at > 0 && at < height && node.contains(document.elementFromPoint(centerX, at));
        const visible = exposed(centerY) && (!passage || (exposed(b.top+1) && exposed(b.bottom-1)));
        if (!visible && role !== 'heading' && !passage) continue;
        let name;
        if (passage) {
            if (node.scrollHeight > node.clientHeight+1 || node.scrollWidth > node.clientWidth+1 ||
                b.left < 0 || b.right > width || b.height > height ||
                Array.from(node.querySelectorAll('*')).some(child =>
                    !child.checkVisibility({opacityProperty:true,visibilityProperty:true}))) continue;
            name = node.innerText.trim().replace(/\s+/g,' ');
            if (name.length > 320) return false;
        } else {
            const references = (node.getAttribute('aria-labelledby') || '').trim().split(/\s+/);
            const label = references.filter(Boolean).slice(0,8)
                .map(id => document.getElementById(id)?.innerText || '').join(' ').trim();
            name = (label || node.getAttribute('aria-label') || node.innerText || node.title || '')
                .trim().replace(/\s+/g,' ').slice(0,160);
        }
        if (!name) continue;
        if (!ids.map.has(node)) ids.map.set(node, 'n' + (++ids.serial));
        const state = ['selected','expanded','checked','current']
            .filter(k => node.hasAttribute('aria-'+k))
            .map(k => k + '=' + node.getAttribute('aria-'+k).slice(0,16)).join(' ');
        elements.push({id:ids.map.get(node), role, name, visible, state,
            enabled:!node.matches(':disabled') && !node.closest('[aria-disabled=true]'),
            top:Math.round(b.top+scrollY), bottom:Math.round(b.bottom+scrollY),
            left:Math.round(b.left), right:Math.round(b.right)});
        if (elements.length > 128) return false;
    }
    const scene = {y, maxY, height, elements};
    if (op === 'observe') return scene;
    if (y !== before.y || height !== before.height || maxY !== before.maxY ||
        elements.length !== before.elements.length ||
        elements.some((el,i) => Object.keys(el).some(key => el[key] !== before.elements[i][key]))) return false;
    let goal;
    if (op === 'scroll') goal = y + argument;
    else if (op === 'top') goal = 0;
    else if (op === 'bottom') goal = maxY;
    else if (op === 'reveal') {
        const match = elements.find(e => e.id === argument && e.enabled &&
            (e.role === 'heading' || e.role === 'passage'));
        if (!match) return false;
        const margin = Math.min(height * 0.21, (height - (match.bottom - match.top)) / 2);
        goal = match.top - Math.round(Math.max(0, margin));
    } else return false;
    goal = Math.max(0, Math.min(maxY, goal));
    if (goal !== y) window.scrollTo({top:goal, behavior:'instant'});
    return goal;
}"""


_strip_context = threading.local()


def _finish_strip():
    import comtypes
    _strip_context.__dict__.clear()
    comtypes.CoUninitialize()


def _strip(hwnd, pid, initial=None):
    """Keep live UIA objects and exception tracebacks on the COM thread."""
    try:
        from next_uia import View
        # Retain only the UIA client and the property request in their
        # dedicated apartment. Reacquire the live tree on every lookup.
        if not hasattr(_strip_context, 'view'):
            _strip_context.view = View(hwnd)
        return _read_strip(hwnd, pid, initial, _strip_context.view)
    except ScopeError:
        return 'scope'
    except Exception as exc:
        # A Future holding a worker exception can otherwise release COM
        # pointers on another thread, possibly after CoUninitialize.
        return type(exc).__name__


def _read_strip(hwnd, pid, initial, view=None):
    from next_uia import U, View
    if view is None:
        view = View(hwnd)
    if view.hwnd != hwnd:
        raise ScopeError('Invalid strip owner')
    if initial is not None:
        if view.pid == pid and win32gui.GetForegroundWindow() == initial:
            target = view.api.ElementFromHandle(hwnd)
            if win32gui.GetForegroundWindow() == initial and owner(hwnd) == pid:
                target.SetFocus()
        return None
    if view.pid != pid or not view.valid():
        raise ScopeError('Focus changed')
    root = view.api.ElementFromHandle(hwnd)
    cond = view.api.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_TabItemControlTypeId)
    rows = root.FindAllBuildCache(U.TreeScope_Descendants, cond, view.cache)
    tabs = {}
    for i in range(rows.Length):
        row = rows.GetElement(i)
        b = row.CachedBoundingRectangle
        if row.CachedIsOffscreen or row.CachedIsPassword or b.left >= b.right or b.top >= b.bottom:
            continue
        tabs[b.left, b.top] = (
            tuple(row.GetCachedPropertyValue(U.UIA_RuntimeIdPropertyId) or ()),
            bool(row.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId)),
            row.CurrentName or '')
    if not view.valid():
        raise ScopeError('Focus changed')
    top = min((y for _, y in tabs), default=0)
    return [value for (_, y), value in sorted(tabs.items()) if abs(y-top) <= 5]


def _title(value):
    # The disposable reader updates a trailing position counter as it scrolls.
    # Exclude it from semantic identity while leaving real title changes visible.
    return re.sub(r'\s+·\s+\d+/\d+$', '', ' '.join(value.split()))[:160]


class Browser:
    """Only address the exact, preselected local documents of this child process."""

    def __init__(self, pages=None):
        import comtypes
        if pages is None:
            base = Path(__file__).parent
            pages = (base / 'next_page.html', base / 'next_pages/rail.html')
        paths = tuple(Path(p).resolve(strict=True) for p in pages)
        if not 1 <= len(paths) <= 10 or any(
                p.drive.startswith('\\') or p.suffix.lower() not in ('.html', '.htm')
                or not p.is_file() for p in paths):
            raise ScopeError('Expected local trial pages')
        self._lock = threading.RLock()
        self._profile = tempfile.TemporaryDirectory(prefix='ImperioNext-', ignore_cleanup_errors=True)
        self._pipe = None
        self._pages = {}
        self._selected = self._previous = None
        self._order = ()
        self._identities = {}
        self._strip_worker = ThreadPoolExecutor(1, initializer=comtypes.CoInitializeEx, initargs=(0,))
        self._next_strip = 0.
        self.hwnd = 0
        try:
            page = paths[0].as_uri()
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
                if len(windows) == 1 and len(targets) == 1 and next(iter(targets.values()))['url'] == page:
                    self.hwnd = windows[0]
                    break
                time.sleep(.05)
            if not self.hwnd:
                raise ScopeError('No isolated browser window')
            first_tab = next(iter(targets))
            self._attach(first_tab, page)
            for path in paths[1:]:
                url = path.as_uri()
                background = self._pipe.call('Target.createTarget', dict(url=url, background=True))
                self._attach(background['targetId'], url)
            if not self.focused() and win32gui.GetForegroundWindow() == first:
                self._strip_worker.submit(_strip, self.hwnd, self.pid, first).result(timeout=2.)
            while time.monotonic() < deadline:
                try:
                    if self.focused() and self.observe().selected == first_tab:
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
        return {t['targetId']: t for t in items if t['type'] == 'page'}

    def _attach(self, target, url):
        call = self._pipe.call
        window = call('Browser.getWindowForTarget', dict(targetId=target))['windowId']
        if self._pages and window != self._window:
            raise ScopeError('Unexpected browser window')
        self._window = window
        session = call('Target.attachToTarget', dict(targetId=target, flatten=True))['sessionId']
        deadline = time.monotonic() + 3
        while True:
            frame = call('Page.getFrameTree', session=session)['frameTree']['frame']
            if frame['url'] == url or time.monotonic() >= deadline:
                break
            time.sleep(.04)
        if frame['url'] != url:
            raise ScopeError('Unexpected document')
        context = call('Page.createIsolatedWorld', dict(frameId=frame['id']), session)
        self._pages[target] = (url, session, context['executionContextId'])
        self._order += (target,)
        self._next_strip = 0.

    def _document(self, target, op='observe', argument=None, before=None, valid=None):
        _, session, context = self._pages[target]
        result = self._pipe.call('Runtime.callFunctionOn', dict(
            functionDeclaration=_DOCUMENT, executionContextId=context, returnByValue=True,
            arguments=[{'value': v} for v in (op, argument, before)]), session, valid)
        if 'exceptionDetails' in result or 'value' not in result['result']:
            raise ScopeError('Document unavailable')
        return result['result']['value']

    def alive(self):
        return bool(self._pipe and self._pipe.proc.poll() is None and owner(self.hwnd) == self.pid)

    def focused(self):
        return self.alive() and foreground(self.hwnd, self.pid)

    def _ordered(self, selected, labels):
        strip = self._strip_worker.submit(_strip, self.hwnd, self.pid).result(timeout=2.)
        if strip == 'scope' or not self.focused():
            raise ScopeError('Strip owner or focus changed')
        if isinstance(strip, str):
            raise StripUnavailable('UIA read failed: '+strip)
        if strip is None:
            raise StripUnavailable('UIA returned no strip')
        if len(strip) > len(labels):
            raise ScopeError('Unexpected accessible tabs')
        selected_count = sum(chosen for _, chosen, _ in strip)
        if len(strip) != len(labels) or selected_count != 1:
            raise StripUnavailable(f'UIA tabs {len(strip)}/{len(labels)}, selected {selected_count}')
        # A renderer can report a tab switch slightly before Chrome updates
        # the accessible strip. Never bind its new ID to the old selected row.
        identity, _, caption = next(row for row in strip if row[1])
        known = self._identities.get(identity)
        if known is not None and known != selected:
            raise ScopeError('Tab selection not settled')
        if labels[selected] not in caption and any(label and label in caption for label in labels.values()):
            raise ScopeError('Tab title not settled')
        remaining = list(self._order)
        result = []
        for identity, chosen, caption in strip:
            if chosen:
                target = selected
            elif self._identities.get(identity) in remaining and self._identities[identity] != selected:
                target = self._identities[identity]
            else:
                candidates = [t for t in remaining if t != selected and labels[t] and labels[t] in caption]
                if not candidates:
                    candidates = [t for t in remaining if t != selected and self._pages[t][0] == 'about:blank']
                if not candidates and len(labels) == 2:
                    candidates = [t for t in remaining if t != selected]
                if not candidates:
                    raise ScopeError('Unidentified tab')
                target = max(candidates, key=lambda t: len(labels[t]))
            if target not in remaining:
                raise ScopeError('Tab identity mismatch')
            remaining.remove(target)
            result.append(target)
        self._identities = {row[0]: target for row, target in zip(strip, result) if row[0]}
        self._order = tuple(result)
        self._next_strip = time.monotonic() + .35

    def observe(self):
        with self._lock:
            if not self.focused():
                raise ScopeError('Focus changed')
            targets = self._targets()
            if {k: v['url'] for k, v in targets.items()} != {t: p[0] for t, p in self._pages.items()}:
                raise ScopeError('Unexpected tab or navigation')
            active = []
            for target in self._pages:
                if not self.focused():
                    raise ScopeError('Focus changed')
                state = self._document(target)
                if state is not None:
                    active.append((target, state))
            if len(active) != 1 or not active[0][1] or not self.focused():
                raise ScopeError('Ambiguous or protected target')
            target, state = active[0]
            labels = {key: _title(meta['title']) for key, meta in targets.items()}
            if any(not label or label.startswith('file:') for key, label in labels.items()
                   if self._pages[key][0] != 'about:blank'):
                raise ScopeError('Missing document title')
            if target != self._selected or time.monotonic() >= self._next_strip:
                self._ordered(target, labels)
            if not self.focused():
                raise ScopeError('Focus changed')
            if target != self._selected:
                self._previous, self._selected = self._selected, target
            self._state = state
            fields = (target, self._order, state['y'], self._previous,
                      tuple(labels[key] for key in self._order), state['maxY'], state['height'],
                      tuple(Element(**item) for item in state['elements']))
            version = hashlib.sha256(repr(fields).encode('utf-8')).hexdigest()[:20]
            return Snapshot(*fields, version)

    def perform(self, op, delta, before, valid):
        with self._lock:
            def guard():
                return valid() and self.focused()

            # The observer may reuse the accessible order for a short time.
            # Every effect needs a fresh order, including a scroll or reveal.
            self._next_strip = 0.
            if not guard() or self.observe() != before:
                raise ScopeError('Stale action')
            expected = before.selected
            goal = None
            if op == 'new' and len(before.tabs) < 10:
                created = self._pipe.call('Target.createTarget', dict(url='about:blank'), valid=guard)
                expected = created['targetId']
                self._attach(expected, 'about:blank')
            elif op in ('select', 'previous'):
                expected = before.previous if op == 'previous' else delta
                if expected not in before.tabs:
                    raise ScopeError('Tab unavailable')
                if expected != before.selected:
                    self._pipe.call('Target.activateTarget', dict(targetId=expected), valid=guard)
            elif (op in ('top', 'bottom') or
                  (op == 'scroll' and type(delta) is int and 0 < abs(delta) <= 1024) or
                  (op == 'reveal' and any(e.id == delta and e.enabled and e.role in LANDMARKS
                                          for e in before.elements))):
                goal = self._document(expected, op, delta, self._state, guard)
                if type(goal) is not int:
                    raise ScopeError('Scroll target changed')
            else:
                raise ScopeError('Unavailable operation')
            deadline = time.monotonic() + .85
            while True:
                try:
                    after = self.observe()
                    if after.selected == expected:
                        break
                except ScopeError:
                    if not self.focused() or goal is not None:
                        raise
                if time.monotonic() >= deadline:
                    raise ScopeError('Target did not settle')
                time.sleep(.02)
            retained = tuple((tab, title) for tab, title in zip(after.tabs, after.titles)
                             if op != 'new' or tab != expected)
            if retained != tuple(zip(before.tabs, before.titles)):
                raise ScopeError('Tab order or titles changed')
            if expected != before.selected and after.previous != before.selected:
                raise ScopeError('Wrong previous tab')
            if goal is not None:
                if (abs(after.y-goal) > 1 or before.max_y != after.max_y or
                        (op == 'top' and after.y != 0) or
                        (op == 'bottom' and abs(after.max_y-after.y) > 1)):
                    raise ScopeError('Scroll effect unverified')
                if op == 'reveal':
                    def landmarks(scene):
                        return [(e.id, e.role, e.name, e.enabled) for e in scene.elements
                                if e.role in LANDMARKS]

                    if landmarks(before) != landmarks(after):
                        raise ScopeError('Document changed during reveal')
                    if not any(e.id == delta and e.role in LANDMARKS and e.enabled and e.visible
                               for e in after.elements):
                        raise ScopeError('Landmark not visible')
            return after

    def oracle(self):
        """Synthetic checks only. UIA selection, visible text and Win32 title telemetry."""
        from next_uia import View, U
        if not self.focused():
            raise ScopeError('Focus changed')
        view = View(self.hwnd)
        if view.pid != self.pid or not view.valid():
            raise ScopeError('Focus changed')
        api = view.api
        root = api.ElementFromHandle(self.hwnd)
        conditions = [api.CreatePropertyCondition(U.UIA_ControlTypePropertyId, role)
                      for role in (U.UIA_TabItemControlTypeId, U.UIA_DocumentControlTypeId,
                                   U.UIA_TextControlTypeId)]
        condition = api.CreateOrCondition(api.CreateOrCondition(*conditions[:2]), conditions[2])
        rows = root.FindAllBuildCache(U.TreeScope_Descendants, condition, view.cache)
        tabs, docs, texts = [], [], []
        for i in range(rows.Length):
            row = rows.GetElement(i)
            if row.CachedIsOffscreen or row.CachedIsPassword:
                continue
            box = row.CachedBoundingRectangle
            if box.right <= box.left or box.bottom <= box.top:
                continue
            if row.CachedControlType == U.UIA_TabItemControlTypeId:
                tabs.append(((box.left, box.top, box.right, box.bottom),
                             bool(row.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId))))
            elif row.CachedControlType == U.UIA_DocumentControlTypeId:
                value = (row.GetCachedPropertyValue(U.UIA_ScrollVerticalScrollPercentPropertyId)
                         if row.GetCachedPropertyValue(U.UIA_ScrollVerticallyScrollablePropertyId)
                         else None)
                docs.append((box, value))
            else:
                texts.append((box, row))
        top = min((rect[1] for rect, _ in tabs), default=0)
        tabs = sorted({item for item in tabs if abs(item[0][1] - top) <= 5})
        selected = [i for i, (_, chosen) in enumerate(tabs) if chosen]
        if len(selected) != 1 or not self.focused():
            raise ScopeError('Inconclusive independent check')
        percent, visible = None, []
        if docs:
            document, percent = max(docs, key=lambda pair: pair[0].bottom-pair[0].top)
            for box, row in texts:
                if (document.top <= (box.top+box.bottom)/2 <= document.bottom and
                        document.left <= (box.left+box.right)/2 <= document.right):
                    name = ' '.join((row.CurrentName or '').split())
                    if name:
                        visible.append(name)
        if not self.focused():
            raise ScopeError('Focus changed')
        title = re.search(r' · (\d+)(?:/(\d+))?(?:\s|$)', win32gui.GetWindowText(self.hwnd))
        y = int(title[1]) if title else None
        maximum = int(title[2]) if title and title[2] else None
        return Oracle(selected[0], len(tabs), percent, y, maximum, tuple(visible))

    def close(self):
        with self._lock:
            try:
                if self._strip_worker:
                    worker, self._strip_worker = self._strip_worker, None
                    try:
                        worker.submit(_finish_strip).result()
                    finally:
                        worker.shutdown()
            finally:
                try:
                    if self._pipe:
                        pipe, self._pipe = self._pipe, None
                        pipe.close()
                finally:
                    self._profile.cleanup()
