"""Use the production UIA snapshot and a document-only metadata cache."""
from collections import Counter
from time import monotonic, sleep
from uuid import uuid4

from check_desktop_browser import Browser
from desk_access import Access, Changed, Refused, ROLES, U
from desk_actions import Action, evidence_set, execute, require_evidence
from records import Node, need


class FixtureError(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise FixtureError(reason)


def elapsed(start):
    return round(1000*(monotonic()-start), 1)


class ReadOnly(Access):
    def pattern(self, *args, **kwargs):
        raise FixtureError('attempted control pattern')


class Scope:
    def __init__(self, page):
        # Browser interpolates the title into both HTML and a JS literal.
        title = ''.join(c if c.isalnum() or c in ' .,-:—«»()' else ' ' for c in page.title)
        self.tag = ' '.join(title.split())[:72]+' '+uuid4().hex[:12]
        self.access = ReadOnly()
        self.html = page.html

    def __enter__(self):
        self.browser = Browser([self.tag], body=[self.html])
        try:
            w, b = self.browser.window, self.browser
            require(w.hwnd == b.hwnd and w.pid == b.pid == b.process.pid and
                    w.browser and w.app == 'chrome.exe', 'unexpected browser')
            self.window = w
            self.access.cancelled = lambda: not self.current()
            self.check()
            self.title = b.title()
            require(' · 0/0' in self.title, 'viewport does not fit')
            # Chrome adds a tab annotation shortly after first paint. Start
            # the paired trial only after that initialization, keeping exact
            # equality of surface (including tab name) throughout each read.
            settle = monotonic()+2.45
            while monotonic() < settle:
                self.check()
                sleep(.06)
            return self
        except BaseException:
            self.browser.close()
            raise

    def __exit__(self, *exc):
        self.access.refs.clear()
        self.browser.close()
        require(self.browser.process.poll() is not None, 'fixture still running')

    def current(self):
        b = self.browser
        if not (b.process.poll() is None and self.window.valid()):
            return False
        title = b.title()
        return title.startswith(self.tag+' · ') and title == getattr(self, 'title', title)

    def check(self):
        require(self.current(), 'lost fixture scope or unexpected scroll')

    def guard(self, scene):
        self.check()
        require(scene.window == self.window and scene.title == self.title and
                not scene.private and not scene.incomplete, 'unsafe snapshot')
        require(len(scene.documents) == len(scene.tabs) == 1 and scene.selected and
                scene.selected.name.startswith(self.tag) and
                scene.documents[0].name.startswith(self.tag), 'unexpected document')

    def capture(self):
        self.check()
        scene = self.access.snapshot(self.window)
        self.guard(scene)
        return scene

    def wait(self, page, timeout=5):
        deadline = monotonic()+timeout
        while monotonic() < deadline:
            self.check()
            scene = self.access.snapshot(self.window)
            if scene.selected and scene.documents and page.oracle(scene):
                self.guard(scene)
                return scene
            sleep(.045)
        raise FixtureError('fixture text stream missing or incomplete')

    def structure(self, scene):
        """Only immutable structure and existing complete leaf evidence enter the join."""
        self.guard(scene)
        api = self.access.api
        cache = api.CreateCacheRequest()
        cache.TreeScope = U.TreeScope_Subtree
        cache.TreeFilter = api.RawViewCondition
        props = {k: getattr(U, 'UIA_'+k+'PropertyId') for k in (
            'ControlType', 'RuntimeId', 'AriaRole', 'IsPassword', 'IsOffscreen',
            'IsGridItemPatternAvailable', 'GridItemRow', 'GridItemColumn',
            'GridItemRowSpan', 'GridItemColumnSpan', 'IsGridPatternAvailable',
            'GridRowCount', 'GridColumnCount')}
        for prop in props.values():
            cache.AddProperty(prop)
        seen = set()
        leaves = {i.uid: i for i in scene.body if i.role in ('Text', 'DataItem')}
        doc, = scene.documents
        source = self.access.refs.get(doc.uid)
        need(source is not None and doc.uid, 'document identity')
        tree = source.BuildUpdatedCache(cache)
        self.check()

        def copy(node, depth, bound=False):
            need(depth <= 18 and len(seen) < 280, 'tree limits')
            get = lambda key: node.GetCachedPropertyValue(props[key])
            uid = tuple(get('RuntimeId') or ())
            need(uid and uid not in seen, 'tree identity')
            seen.add(uid)
            role = ROLES.get(node.CachedControlType, 'Control')
            need(not node.CachedIsPassword and role not in ('Edit', 'Window')
                 and (role == 'Document') == (depth == 0), 'unsafe branch')
            aria = (get('AriaRole') or '').strip().lower()
            grid = size = ()
            if get('IsGridItemPatternAvailable'):
                grid = tuple(get('GridItem'+p) for p in ('Row', 'Column', 'RowSpan', 'ColumnSpan'))
            if get('IsGridPatternAvailable'):
                size = get('GridRowCount'), get('GridColumnCount')
            name = ''
            # Chrome exposes named grid cells as DataItems and their text
            # again as raw-only children, also below the heading. Consume
            # only independently observed visible leaves from the flat cache.
            if role == 'Text' and uid not in leaves:
                need(bound, 'unbound raw text')
            elif role == 'Text' or role == 'DataItem' and (grid or aria in (
                    'columnheader', 'cell', 'gridcell')):
                item = leaves.pop(uid, None)
                need(item and uid in self.access.refs and not node.CachedIsOffscreen
                     and item.enabled and item.visible and item.complete_name, 'unusable text')
                name = item.name
            kids = node.GetCachedChildren()
            count = kids.Length if kids else 0
            need(count <= 100, 'child count')
            children = tuple(copy(kids.GetElement(i), depth+1, bound or bool(name))
                             for i in range(count))
            return Node(uid, role, aria, children, name, grid, size)

        result = copy(tree, 0)
        need(result.uid == doc.uid and not leaves, 'incomplete join')
        self.check()
        return result

    def verify(self, before, item, tree=None):
        """Plain visible-only read plus a second complete immutable proof if bound."""
        def forbidden():
            raise FixtureError('attempted action')

        self.check()
        require_evidence(before, item)
        if not item.visible:
            raise Refused('Не видно')
        result = execute(self.access, before, Action('inspect', item), self.current,
                         self.current, attempting=forbidden)
        require(result.verified and not result.changed and result.detail == item.name,
                'unexpected inspection effect')
        self.guard(result.scene)
        if tree is not None and self.structure(result.scene) != tree:
            raise Changed()
        final = self.capture()
        if (final.surface != before.surface or evidence_set(final) != evidence_set(before)
                or final.by_id(item.uid) != item):
            raise Changed()
        if tree is not None and self.structure(final) != tree:
            raise Changed()
        self.access.require_document(final, item)
        self.check()
        return final


def topology(tree):
    return dict(Counter(f'{n.role}/{n.aria}/'+('grid' if n.grid else '-') for n in tree.walk()))
