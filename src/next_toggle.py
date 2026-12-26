"""UIA checkbox provider for the isolated speech lab. Never attach to a user's app."""
from dataclasses import dataclass, replace
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import re
import time

import comtypes
import pymorphy3

from focus import foreground, owner
from perception import U, View, get_pattern


class NoUniqueTarget(RuntimeError):
    pass


@dataclass(frozen=True)
class Box:
    runtime: tuple
    name: str
    bounds: tuple
    enabled: bool
    checked: int


class Names:
    """Only exact labels and unambiguous noun inflections. No fuzzy ranking."""
    def __init__(self, bilingual=False):
        self.morph = pymorphy3.MorphAnalyzer()
        self.translate = []
        if bilingual:
            import ctranslate2
            import sentencepiece
            root = Path(__file__).resolve().parents[1] / '.local'
            for direction in ('ru_en', 'en_ru'):
                path = root / f'translate-{direction}-1_9'
                pieces = sentencepiece.SentencePieceProcessor(model_file=str(path / 'sentencepiece.model'))
                engine = ctranslate2.Translator(str(path / 'model'), compute_type='int8', intra_threads=2)
                self.translate.append((pieces, engine))

    def variants(self, phrase):
        names = {phrase}
        if not re.fullmatch('[а-яё]+', phrase):
            return names
        lemmas = {p.normal_form for p in self.morph.parse(phrase)
                  if p.is_known and p.tag.POS == 'NOUN' and p.tag.number == 'sing'
                  and p.tag.case in ('nomn', 'accs')}
        if len(lemmas) != 1:
            return names
        word = lemmas.pop()
        names.add(word)
        # Optional lab comparison. Round trips can reject plausible translations.
        pair = []
        for pieces, engine in self.translate:
            result = engine.translate_batch([pieces.encode(pair[-1] if pair else word, out_type=str)],
                                            beam_size=1, max_decoding_length=16)
            pair.append(pieces.decode(result[0].hypotheses[0]).strip().casefold())
        if pair and pair[-1] == word and re.fullmatch('[a-z]+', pair[0]):
            names.add(pair[0])
        return names


class Checkboxes:
    def __init__(self, child, hwnd, names):
        self.child, self.hwnd, self.names = child, hwnd, names
        if child.poll() is not None or owner(hwnd) != child.pid:
            raise RuntimeError('Expected the launched child window')
        # Keep UIA proxies on one MTA for the full lifetime of this provider.
        self.worker = ThreadPoolExecutor(1, initializer=comtypes.CoInitializeEx, initargs=(0,))

    def close(self):
        self.worker.submit(comtypes.CoUninitialize).result()
        self.worker.shutdown()

    def focused(self):
        return self.child.poll() is None and foreground(self.hwnd, self.child.pid)

    def _read(self):
        if not self.focused():
            raise RuntimeError('Lost lab focus')
        view = View(self.hwnd)
        rows = view.snapshot()
        if view.private or not self.focused():
            raise RuntimeError('Incomplete or protected view')
        boxes, refs = [], {}
        for row in rows:
            if row['role'] != 'CheckBox':
                continue
            identity = row.get('runtime')
            if not identity or identity in refs or 'Toggle' not in row['ops']:
                raise RuntimeError('Ambiguous UIA identity or pattern')
            boxes.append(Box(identity, row['name'], tuple(row['box']), row['enabled'], row['on']))
            refs[identity] = view.refs[row['id']]
        return tuple(boxes), refs

    def observe(self):
        return self.worker.submit(lambda: self._read()[0]).result()

    def perform(self, op, action, before, valid):
        if op != 'set' or action.op not in ('on', 'off') or not action.target or not valid():
            raise RuntimeError('Unsupported or withdrawn step')
        variants = self.names.variants(action.target)
        matches = [box for box in before if box.name.casefold() in variants]
        if len(matches) != 1:
            raise NoUniqueTarget('Expected a unique label')
        return self.worker.submit(self._set, matches[0], int(action.op == 'on'), before, valid).result()

    def _set(self, box, desired, before, valid):
        current, refs = self._read()
        if before != current or not box.enabled or box.checked not in (0, 1):
            raise RuntimeError('State changed or unavailable')
        node = refs[box.runtime]
        toggle = get_pattern(node, 'Toggle')
        bounds = node.CurrentBoundingRectangle
        if (node.CurrentProcessId != self.child.pid or node.CurrentControlType != U.UIA_CheckBoxControlTypeId
                or node.CurrentIsPassword or node.CurrentIsOffscreen or not node.CurrentIsEnabled
                or (bounds.left, bounds.top, bounds.right, bounds.bottom) != box.bounds
                or tuple(node.GetRuntimeId()) != box.runtime or node.CurrentName.strip() != box.name
                or toggle.CurrentToggleState != box.checked or not self.focused() or not valid()):
            raise RuntimeError('Withdrawn or stale checkbox')
        if desired == box.checked:
            return current
        toggle.Toggle()
        expected = tuple(replace(x, checked=desired) if x == box else x for x in before)
        deadline = time.monotonic() + .6
        while valid() and time.monotonic() < deadline:
            after = self._read()[0]
            if after == expected:
                return after
            if after != before:
                break
            time.sleep(.025)
        raise RuntimeError('Checkbox change not verified')
