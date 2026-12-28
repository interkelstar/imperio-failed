"""Fixture-local, read-only UIA observer. No desktop capture or CDP."""
from contextlib import contextmanager
from hashlib import sha256
import re
import time
from unittest.mock import patch


WRITE = "document.title=label+' · '+Math.round(scrollY)+'/'+max+' · '+mask+' · '+innerHeight;"
SILENT = 'void (' + WRITE.removeprefix('document.title=').removesuffix(';') + ');'
SCALE = 1_000_000  # Normalized UIA scroll position. Never a CSS pixel count.


@contextmanager
def generated_pages(h, mode):
    """Apply a single substitution in private, freshly generated local files."""
    original = h.pages
    identity = {}

    def generate(root, seed, document):
        order, paths = original(root, seed, document)
        if len(order) != 4 or len(paths) != 4 or mode not in ('marked', 'plain'):
            raise RuntimeError('Unexpected fixture')
        for key, path in zip(order, paths):
            if path.resolve().parent != root.resolve() or path.suffix != '.html':
                raise RuntimeError('Not a local study page')
            raw = path.read_bytes()
            if raw.count(WRITE.encode()) != 1 or SILENT.encode() in raw:
                raise RuntimeError('Unrecognized telemetry statement')
            if mode == 'plain':
                path.write_bytes(raw.replace(WRITE.encode(), SILENT.encode()))
            actual = path.read_bytes()
            if actual.replace(SILENT.encode(), WRITE.encode()) != raw:
                raise RuntimeError('Unrelated change to fixture')
            identity[key] = (sha256(raw).hexdigest(), sha256(actual).hexdigest())
        return order, paths

    with patch.object(h, 'pages', generate):
        yield identity


def observer(h):
    """Both variants use identical instrumentation outside the document."""
    c, U = h.c, h.c.U
    gui = c.win32gui

    class Probe:
        def __init__(self, browser):
            self.browser = browser
            self.view = c.View(browser.hwnd)
            self.api = api = self.view.api
            tests = [api.CreatePropertyCondition(U.UIA_ControlTypePropertyId, role)
                     for role in (U.UIA_TabItemControlTypeId, U.UIA_DocumentControlTypeId,
                                  U.UIA_TextControlTypeId)]
            self.condition = api.CreateOrCondition(api.CreateOrCondition(*tests[:2]), tests[2])

        def hit(self, text, box):
            """The centre must belong to this window and to this exact text."""
            win = self.browser
            pt = (box.left+box.right)//2, (box.top+box.bottom)//2

            def ours():
                if not win.focused():
                    return False
                owner = gui.WindowFromPoint(pt)
                return bool(owner and gui.GetAncestor(owner, 2) == win.hwnd and win.focused())

            if not ours():
                return False
            node = self.api.ElementFromPoint(U.tagPOINT(*pt))
            if not ours() or not node:
                return False
            # Chrome may expose an inline text box below a StaticText row.
            # Do not accept an unrelated element with the same caption.
            for _ in range(3):
                if not node or not ours() or node.CurrentIsPassword:
                    return False
                if self.api.CompareElements(node, text):
                    return ours()
                if node.CurrentControlType in (U.UIA_DocumentControlTypeId, U.UIA_WindowControlTypeId):
                    return False
                node = self.api.RawViewWalker.GetParentElement(node)
            return False

        def read(self, *, sample_text):
            win = self.browser
            raw = win.caption()
            if not raw or self.view.pid != win.pid or not self.view.valid():
                return None
            key = raw[0]
            root = self.api.ElementFromHandle(win.hwnd)
            if not root or root.CurrentIsPassword:
                return None
            rows = root.FindAllBuildCache(U.TreeScope_Descendants, self.condition, self.view.cache)
            tabs, docs, texts = [], [], []
            if not win.focused() or rows.Length > 500:
                return None
            for index in range(rows.Length):
                item = rows.GetElement(index)
                if item.CachedIsPassword:
                    return None
                if item.CachedIsOffscreen:
                    continue
                box = item.CachedBoundingRectangle
                if box.right <= box.left or box.bottom <= box.top:
                    continue
                if item.CachedControlType == U.UIA_TabItemControlTypeId:
                    selected = item.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId)
                    tabs.append((box.left, bool(selected)))
                elif item.CachedControlType == U.UIA_DocumentControlTypeId:
                    docs.append((item, box))
                else:
                    texts.append((item, box))
            if len(docs) != 1 or len(tabs) != len(win.order) or not win.focused():
                return None
            active = [win.order[i] for i, (_, yes) in enumerate(sorted(tabs)) if yes]
            if active != [key]:
                return None
            document, rect = docs[0]
            if not document.GetCachedPropertyValue(U.UIA_ScrollVerticallyScrollablePropertyId):
                return None
            value = document.GetCachedPropertyValue(U.UIA_ScrollVerticalScrollPercentPropertyId)
            if not isinstance(value, (int, float)) or not 0 <= value <= 100:
                return None
            title, notes = h.PAGES[key]
            if not win.focused() or not (document.CurrentName or '').startswith(title):
                return None
            page, index, phrase = h.FACTS[win.fact]
            mask = 0
            centred = False
            if sample_text or key == page and value > 0:
                # Only compare to the known paragraphs. Never export UIA labels.
                known = {sentence: i for i, (_, sentence) in enumerate(notes)}
                for item, box in texts:
                    if not (rect.top <= box.top < box.bottom <= rect.bottom
                            and rect.left <= box.left < box.right <= rect.right):
                        continue
                    if not win.focused():
                        return None
                    name = ' '.join((item.CurrentName or '').split())
                    if name in known:
                        mask |= 1 << known[name]
                        if key == page and name == phrase:
                            centred = self.hit(item, box)
            end = win.caption()
            if not end or end[0] != key or not self.view.valid():
                return None
            shown = bool(key == page and mask & (1 << index))
            return dict(key=key, count=len(tabs), order=win.order,
                        y=round(SCALE*value/100), max_y=SCALE, percent=value,
                        viewport=rect.bottom-rect.top, mask=mask, first_pair=mask & 3 == 3,
                        last_visible=bool(mask & (1 << (len(notes)-1))),
                        text_visible=shown, centre_hit=centred, fact=shown and centred)

    class Browser(h.Browser):
        latest = None

        def caption(self):
            # Identity/diagnostic sampling only. The numeric title suffix is
            # never passed to the position, answer or hit-test estimator.
            if not self.focused():
                return None
            title = gui.GetWindowText(self.hwnd)
            if not self.focused():
                return None
            for key in self.order:
                label = h.PAGES[key][0]
                if title == label or title.startswith(label+' '):
                    marker = re.match(re.escape(label)+r' · (\d+)/(\d+) · (\d+) · (\d+)\b', title)
                    return key, tuple(map(int, marker.groups())) if marker else None
            return None

        def observe(self):
            probe = Probe(self)
            deadline = time.monotonic() + 3
            while self.focused() and time.monotonic() < deadline:
                try:
                    state = probe.read(sample_text=True)
                except Exception:
                    state = None
                if state:
                    return state
                time.sleep(.045)
            raise RuntimeError('No independent browser observation')

        def paragraph(self):
            # Keep all UIA objects on their owning apartment. The Qt thread
            # consumes immutable, short-lived observations from the watcher.
            sample = self.latest
            if sample and time.monotonic() - sample[0] < .25:
                state = sample[1]
                raw = self.caption()
                if state['fact'] and raw and raw[0] == state['key']:
                    return state['key'], state['y'], state['max_y'], state['mask']
            return None

    class Record(h.Record):
        def __init__(self, case, target, pcm):
            super().__init__(case, target, pcm)
            self.labels = []
            self.probes = []
            self.misses = self.samples = 0
            self.gap = 0

        def watch(self, session):
            c.comtypes.CoInitializeEx(0)
            try:
                super().watch(session)
            finally:
                c.comtypes.CoUninitialize()

        def _monitor(self, session):
            probe = Probe(self.target)
            deadline = 0
            last = 0
            while not self.stop.is_set():
                if not self.target.focused():
                    self.lost = True
                    session.cancel()
                    return
                prompt = session.prompt
                if prompt:
                    self.reviews.append((self.now(), 'refused', False))
                    self.blocked.append('Unexpected approval')
                    prompt[2](False)
                    session.cancel()
                    return
                raw = self.target.caption()
                if raw and (not self.labels or self.labels[-1][1] != raw):
                    if not self.labels or self.labels[-1][1][0] != raw[0]:
                        deadline = 0
                    self.labels.append((self.now(), raw))
                if self.now() >= deadline:
                    start = self.now()
                    try:
                        state = probe.read(sample_text=False)
                    except Exception:
                        state = None
                    stamp = self.now()
                    if state is not None:
                        self.samples += 1
                        self.gap = max(self.gap, stamp-last)
                        last = stamp
                        self.target.latest = time.monotonic(), state
                        position = state['key'], state['y'], SCALE
                        if not self.captions or self.captions[-1][1] != position:
                            self.captions.append((stamp, position))
                        point = (state['key'], state['percent'], state['viewport'],
                                 state['text_visible'], state['centre_hit'])
                        if not self.probes or self.probes[-1][2] != point:
                            self.probes.append((start, stamp, point))
                    else:
                        self.misses += 1
                    deadline = max(start+75, stamp+20)
                self.stop.wait(.014)
            self.gap = max(self.gap, self.now()-last)

        def result(self, *args):
            row = super().result(*args)
            if row.get('kind') == 'scope':
                return row
            row.update(raw_labels=self.labels, uia_changes=self.probes,
                       uia_misses=self.misses, uia_samples=self.samples,
                       max_observation_gap_ms=self.gap, scored_by_reference=row['ok'])
            # A change in the foreground label must be accounted for even
            # if a transient tab escaped the structured observation.
            last = row['before']['key']
            path = []
            for _, (key, _) in self.labels:
                if key != last:
                    path.append(key)
                    last = key
            row['caption_path'] = path
            row['ok'] &= bool(self.captions and path == row['observed_tabs'] and self.gap < 500)
            return row

    return Browser, Record
