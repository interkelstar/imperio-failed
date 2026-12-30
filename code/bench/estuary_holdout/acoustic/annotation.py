"""Verify a late Chrome decoration on our own disposable home page only."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
try:
    import run as controller
    import measure
finally:
    sys.path.pop(0)


def main(args):
    verified = controller.require
    raw = args[-1:] == ['--codepoints']
    details = raw or args[-1:] == ['--suffix']
    if details:
        args = args[:-1]
    verified(sys.flags.isolated and sys.dont_write_bytecode and len(args) == 3
             and Path(sys.executable).resolve() == controller.PYTHON, 'Use the installed interpreter')
    controller.verified_seal(args[2])
    identity = controller.package(Path(args[0]), args[1], full=False)
    h, suite, (Browser, _) = controller.load()
    file = HERE/'evidence/interrupted'/('decoration.json' if raw else 'suffix.json' if details else 'annotation.json')
    verified(not file.exists(), 'Refusing to overwrite receipts')
    observations = []
    with h.c.trial_owner(), patch.object(h, 'HERE', controller.LOCAL), h.temporary_profile() as root, ExitStack() as context:
        key = suite.CASES[0].key
        emit, checksums = controller.generated(h, suite, key)
        context.enter_context(patch.object(h, 'pages', emit))
        target = Browser(Path(root), 'Chrome', suite.seed(key), suite.fixture(key)['site'], suite.FACT_KEY[key])
        context.callback(target.close)
        original = target.observe()
        start = time.monotonic()
        verified(target.prepared and original['fact'] and original['key'] == 'home', 'No known source')
        title = h.labels['home'][0]
        u = h.c.U
        view = h.c.View(target.hwnd)
        api = view.api
        condition = api.CreateOrCondition(*[api.CreatePropertyCondition(u.UIA_ControlTypePropertyId, role)
            for role in (u.UIA_TabItemControlTypeId, u.UIA_DocumentControlTypeId)])
        while target.focused() and time.monotonic()-start < 4:
            verified(target.caption() == ('home', 0) and view.pid == target.pid and view.valid(), 'Not home')
            root_element = api.ElementFromHandle(target.hwnd)
            items = root_element.FindAllBuildCache(u.TreeScope_Descendants, condition, view.cache)
            docs, selected = [], []
            for i in range(items.Length):
                item = items.GetElement(i)
                verified(not item.CachedIsPassword and target.focused(), 'Inert test surface only')
                if item.CachedIsOffscreen:
                    continue
                if item.CachedControlType == u.UIA_DocumentControlTypeId:
                    docs.append(item)
                elif item.GetCachedPropertyValue(u.UIA_SelectionItemIsSelectedPropertyId):
                    selected.append(item)
            tab, = selected
            doc, = docs
            doc_id, tab_id = measure.identity(doc, u), measure.identity(tab, u)
            verified(doc_id == original['documents'] and tab_id == original['tabs'][0]
                     and target.focused() and doc.CurrentName == title, 'Unknown selected source')
            name = tab.CurrentName or ''
            prefix, found, suffix = name.partition(title)
            verified(found == title and len(prefix) <= 24 and target.caption() == ('home', 0)
                     and target.focused(), 'Unknown label')
            observations.append(dict(ms=round(1000*(time.monotonic()-start)), tab=tab_id,
                                     doc=doc_id, prefix=[ord(c) for c in prefix], suffix_size=len(suffix)))
            if (details and prefix == 'Вкладка "' and len(suffix) == 27
                    and (raw or suffix.startswith('"') and all(c.isalpha() or c in '" ,:.-' for c in suffix))):
                observations[-1]['suffix'] = [ord(c) for c in suffix]
            time.sleep(.045)
    controller.write(file, dict(identity=identity, html=checksums, observations=observations))
    for i, row in enumerate(observations):
        if not i or row['prefix'] != observations[i-1]['prefix'] or i == len(observations)-1:
            print(row, json.dumps(''.join(map(chr, row.get('suffix', [])))))


if __name__ == '__main__':
    main(sys.argv[1:])
