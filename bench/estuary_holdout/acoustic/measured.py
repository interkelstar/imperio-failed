"""Independent UIA and native caption sampler derived from stable_observer."""
from hashlib import sha256
import re
import time

SCALE = 1_000_000


def identity(el, u):
    rid = tuple(el.GetCachedPropertyValue(u.UIA_RuntimeIdPropertyId) or ())
    if not rid:
        raise ValueError('Missing UIA identity')
    return sha256(str(rid).encode('ascii')).hexdigest()[:24]


def observer(h, suite):
    """Keep the original foreground, capture, effect and gesture guards."""
    c, U = h.c, h.c.U
    gui = c.win32gui

    class Probe:
        def __init__(self, browser):
            self.browser = browser
            self.view = c.View(browser.hwnd)
            self.api = api = self.view.api
            self.view.cache.AddProperty(U.UIA_ScrollVerticalViewSizePropertyId)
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
                    tabs.append((box.left, bool(selected), item))
                elif item.CachedControlType == U.UIA_DocumentControlTypeId:
                    docs.append((item, box))
                else:
                    texts.append((item, box))
            if len(docs) != 1 or len(tabs) != len(win.order) or not win.focused():
                return None
            tabs.sort(key=lambda t: t[0])
            active = [win.order[i] for i, (_, yes, _) in enumerate(tabs) if yes]
            if active != [key]:
                return None
            ids, versions, wrapped = [], [], []
            for tab, (_, _, element) in zip(win.order, tabs):
                if not win.focused():
                    return None
                label = element.CurrentName or ''
                matches = [i for i, text in enumerate(h.labels[tab]) if label.startswith(text)]
                wrapped.append(not matches)
                if not matches:
                    # The verified synthetic tab can gain a Chrome memory
                    # report. Require the exact full known title in quotes,
                    # the complete browser wording and a numeric MB amount.
                    matches = [i for i, text in enumerate(h.labels[tab])
                               if re.fullmatch('Вкладка "'+re.escape(text)
                                               +r'" использует [0-9]+(?:,[0-9]+)? МБ памяти', label)]
                if not matches:
                    return None
                versions.append(matches[-1])
                ids.append(identity(element, U))
            if len(set(ids)) != len(tabs) or versions[win.order.index(key)] != raw[1]:
                return None
            document, rect = docs[0]
            if not document.GetCachedPropertyValue(U.UIA_ScrollVerticallyScrollablePropertyId):
                return None
            value = document.GetCachedPropertyValue(U.UIA_ScrollVerticalScrollPercentPropertyId)
            if not isinstance(value, (int, float)) or not 0 <= value <= 100:
                return None
            view = document.GetCachedPropertyValue(U.UIA_ScrollVerticalViewSizePropertyId)
            if not isinstance(view, (int, float)) or not 0 < view < 100:
                return None
            _, notes = h.PAGES[key]
            if not win.focused() or document.CurrentName != h.labels[key][raw[1]]:
                return None
            page, index, phrase = h.FACTS.get(win.fact, (None, 0, None))
            mask = 0
            centred = last_hit = False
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
                        if name == notes[-1][1]:
                            last_hit = centred if key == page and name == phrase else self.hit(item, box)
            end = win.caption()
            if end != raw or not self.view.valid():
                return None
            shown = bool(key == page and mask & (1 << index))
            return dict(key=key, count=len(tabs), order=win.order,
                        y=round(SCALE*value/100), max_y=SCALE, percent=value,
                        # The inherited small-motion threshold uses the same
                        # units for position, scrollable distance and viewport.
                        viewport=round(SCALE*view/(100-view)), height_px=rect.bottom-rect.top,
                        view=view, mask=mask, first_pair=mask & 3 == 3,
                        last_visible=bool(mask & (1 << (len(notes)-1)) and last_hit),
                        documents=identity(document, U), tabs=ids, versions=versions, wrapped=wrapped,
                        text_visible=shown, centre_hit=centred, fact=shown and centred)

    class Browser(h.Browser):
        latest = None
        origin = None

        def caption(self):
            # Keep only a known synthetic page identity and title variant.
            if not self.focused():
                return None
            title = gui.GetWindowText(self.hwnd)
            if not self.focused():
                return None
            for key in self.order:
                for v in reversed(range(len(h.labels[key]))):
                    label = h.labels[key][v]
                    if title == label or title.startswith(label+' '):
                        return key, v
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
                if (state['fact'] and raw and raw[0] == state['key']
                        and state['versions'][self.order.index(raw[0])] == raw[1]):
                    return state['key'], state['y'], state['max_y'], state['mask']
            return None

    class Record(h.Record):
        def __init__(self, case, target, pcm):
            target.latest = None
            super().__init__(case, target, pcm)
            if target.origin is None:
                target.origin = self.before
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
                        state = probe.read(sample_text=True)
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
                        point = (state['key'], state['percent'], state['height_px'],
                                 state['text_visible'], state['centre_hit'],
                                 state['versions'], state['tabs'], state['documents'], state['wrapped'])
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
            row.update(labels=self.labels, uia_changes=self.probes,
                       uia_misses=self.misses, uia_samples=self.samples,
                       max_observation_gap_ms=self.gap, reference_ok=row['ok'])
            # A change in the foreground label must be accounted for even
            # if a transient tab escaped the structured observation.
            last = row['before']['key']
            path = []
            for _, (key, _) in self.labels:
                if key != last:
                    path.append(key)
                    last = key
            row['caption_path'] = path
            key = self.case.key
            case = suite.TASKS[key]
            before, after = row['before'], row['after']
            anchor = self.target.origin
            row['identity_ok'] = bool(
                before['tabs'] == after['tabs'] == anchor['tabs']
                and all(p[6] == anchor['tabs'] for _, _, p in self.probes))
            row['origin'] = anchor['documents']
            row['document_ok'] = bool(
                (after['key'] != 'home' or after['documents'] == row['origin'])
                and all(p[0] != 'home' or p[7] == row['origin'] for _, _, p in self.probes))
            row['rename_required'] = bool(case.get('rename'))
            row['rename_observed'] = False
            if row['rename_required']:
                destination = case['route'][0]
                slot = after['order'].index(destination)
                versions = [v for _, (page, v) in self.labels if page == destination]
                snapshots = [p for _, _, p in self.probes if p[0] == destination]
                row['rename_observed'] = bool(
                    not any(before['versions']) and versions == [0, 1]
                    and snapshots and snapshots[0][5][slot] == 0 and snapshots[-1][5][slot] == 1
                    and after['key'] == destination and after['versions'][slot] == 1
                    and all(p[7] == after['documents'] for p in snapshots))
            same_doc = {}
            for _, _, p in self.probes:
                if same_doc.setdefault(p[0], p[7]) != p[7]:
                    row['document_ok'] = False
            row['document_ok'] &= bool(same_doc.get(after['key']) == after['documents']
                                       and same_doc.get(before['key']) == before['documents'])
            row['ok'] &= bool(self.captions and self.labels and path == row['observed_tabs']
                              and self.gap < 500 and row['identity_ok'] and row['document_ok']
                              and not row['one_pixel']
                              and (not row['rename_required'] or row['rename_observed']))
            if self.case.transitions[-1:] == ('end',):
                row['ok'] &= after['percent'] == 100
            if not row['rename_required']:
                row['ok'] &= all(not version for _, (_, version) in self.labels)
            if 'fact' in self.case.transitions:
                # An exact answer cannot be credited on bounds alone.
                row['ok'] &= bool(after['centre_hit'] and
                                  any(p[0] == after['key'] and p[3] and p[4]
                                      for _, _, p in self.probes))
            return row

    return Browser, Record
