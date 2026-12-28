"""Per-gesture, read-only tab ranking. No UIA objects and no effect permissions."""
from dataclasses import dataclass
from threading import Event

import numpy as np

from desk_ground import tab_rows, catalog, comparable, TAB_KIND
from next_relevance import Encoder, clear_winner


class EvidenceIndex:
    """Gesture-local passage representations. No private text or vectors survive discard."""
    def __init__(self):
        self._rows = {}
        self._encoder = None
        self._query = None

    def prepare(self, scene, encoder, current):
        # Warm only a bounded part of an already authorized document. The
        # foreground resolver still considers every candidate in fresh order.
        if (scene.private or not scene.window.browser or not scene.documents
                or not current()):
            return
        names = list(dict.fromkeys(i.name[:200] for i in scene.body
                                   if i.name and (i.visible or 'ScrollItem' in i.ops)))
        if len(names) <= 24 and sum(map(len, names)) <= 3300:
            return
        if encoder is not self._encoder:
            self._encoder, self._rows, self._query = encoder, {}, None
        names = [name for name in names if name not in self._rows]
        limit = 192-len(self._rows)
        for start in range(0, min(limit, len(names)), 8):
            if not current():
                return
            batch = names[start:min(start+8, limit)]
            features = encoder.encode(['passage: '+name for name in batch])
            if not current():
                return
            # One background writer. Foreground queries never wait on it.
            self._rows.update(zip(batch, features))

    def for_request(self, encoder):
        return self if encoder is not None and encoder is self._encoder else encoder

    def scores(self, words, names):
        encoder = self._encoder
        cached = self._rows.copy()
        missing = list(dict.fromkeys(n for n in names if n not in cached))
        query = self._query
        if query is None or query[0] != words:
            matrix = encoder.encode(['query: '+words]+['passage: '+n for n in missing])
            self._query = query = (words, matrix[0])
            cached.update(zip(missing, matrix[1:]))
        elif missing:
            cached.update(zip(missing, encoder.encode(['passage: '+n for n in missing])))
        return np.stack([cached[n] for n in names]) @ query[1]


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def pooled(tokens, distinct):
    # Give every token a positive weight, including shared text and digits.
    weight = np.square(np.maximum(distinct, 0.))
    return unit((weight + weight.mean() + 1e-8) @ tokens)


class Titles:
    """Transient local token comparison against every title on the strip."""
    def __init__(self, documents):
        self.start = np.cumsum([0]+[len(d) for d in documents[:-1]])
        self.tokens = unit(np.concatenate(documents))
        features = []
        for i, (start, name) in enumerate(zip(self.start, documents)):
            # Tile by title to bound the temporary matrix even at 24 x 128 tokens.
            rows = self.tokens[start:start+len(name)]
            part = np.maximum.reduceat(rows @ self.tokens.T, self.start, axis=1)
            part[:, i] = -1
            features.append(pooled(name, 1.-part.max(axis=1)))
        self.keys = np.stack(features)

    def ranks(self, query):
        interaction = np.maximum.reduceat(unit(query) @ self.tokens.T, self.start, axis=1)
        best = np.partition(interaction, -2, axis=1)[:, -2:]
        focus = pooled(query, best[:, 1]-best[:, 0])
        return focus @ self.keys.T, int(interaction.mean(axis=0).argmax())


def distinct(a, b, best):
    return clear_winner(a, best, .40, .12) and (
        clear_winner(b, best, .84, .04)
        or clear_winner(a, best, .55, .25) and clear_winner(b, best, .80, .03))


def tail_conflict(retrieval, tokens, tabs, proposed, current):
    """Negative evidence only. A later subject can contradict a disputed choice."""
    if not current():
        raise InterruptedError
    names = [t.name for t in tabs]
    if (getattr(retrieval, 'comparison', None) is None
            or not tokens or not 2 <= len(tabs) <= 24 or proposed not in tabs
            or not all(names) or not all(t.complete_name for t in tabs)
            or sum(map(len, names)) > 3300):
        return True
    tails = [' '.join(tokens[-n:]) for n in range(1, min(len(tokens), 24)+1)]
    scores = []
    for encoder, query, passage in ((retrieval.comparison, '', ''), (retrieval, 'query: ', 'passage: ')):
        if not current():
            raise InterruptedError
        docs, complete = encoder.features([passage+n for n in names])
        if not current():
            raise InterruptedError
        if complete is None:
            return True
        parts, complete = encoder.features([query+t for t in tails])
        if not current():
            raise InterruptedError
        if complete is None:
            return True
        matrix = parts @ docs.T
        if matrix.shape != (len(tails), len(names)) or not np.isfinite(matrix).all():
            return True
        scores.append(matrix)
    for left, right in zip(*scores, strict=True):
        best = int(left.argmax())
        if tabs[best] != proposed and distinct(left, right, best):
            return True
    return False


def rival_source(engine, retrieval, words, tabs, current):
    """Withhold a proposed scroll only. A title can never supply an action."""
    from desk_intent import wrong_source, conflicting_page
    names = [tab.name for tab in tabs]
    chosen = [i for i,tab in enumerate(tabs) if tab.selected]
    if (len(chosen) != 1 or len(tabs) < 2 or len(tabs) > 24 or not all(names)
            or not all(tab.complete_name for tab in tabs)):
        return False
    active, = chosen

    def conflict(scores, floor, gap):
        rival = int(np.argmax(scores))
        return (rival != active and scores[rival] >= floor and
                scores[rival] - scores[active] >= gap)

    if not current():
        raise InterruptedError
    vectors = retrieval.comparison.encode([words,*names])
    if not current():
        raise InterruptedError
    mini = vectors[1:] @ vectors[0]
    meaning = retrieval.scores(words,names)
    if not (conflict(mini, .30, .13) or conflict(meaning, .80, .05)):
        return False
    if not current():
        raise InterruptedError
    if wrong_source(engine, words, names, active, current):
        return True
    if not current():
        raise InterruptedError
    # A relative yes/no judgment may miss a particular named destination.
    # Compare a separate identity estimate to both independent rankings.
    leader = int(np.argmax(mini))
    rival = leader if leader == int(np.argmax(meaning)) else None
    return conflicting_page(engine, words, names, active, rival, current)


class Agreement:
    """Never start a match on the supplementary view. Drop a broken chain."""
    def __init__(self):
        self.last = ''
        self.anchors = []
        self.item = None

    def update(self, phrase, primary, secondary):
        target = primary or secondary
        if not target or target != self.item or not phrase.startswith(self.last):
            self.anchors.clear()
        self.last = phrase
        self.item = target
        # A later strong observation can end mid-word. Retain the earlier
        # complete one only through consecutive agreements on that item.
        self.anchors = [*self.anchors[-7:], phrase if primary else '']
        if primary:
            return primary
        for anchor in self.anchors:
            if not anchor:
                continue
            suffix = phrase[len(anchor):].lstrip('.,!?…:;')
            if suffix and suffix[0].isspace() and any(ch.isalnum() for ch in suffix):
                return secondary


@dataclass
class TabIndex:
    items: tuple
    mini: object
    retrieval: object
    names: object
    topics: object
    tokens: tuple = ()

    @classmethod
    def create(cls, scene, retrieval, current):
        items = scene.tabs
        if not current() or not 2 <= len(items) <= 24 or scene.incomplete or scene.private:
            return
        if not all(item.complete_name for item in items):
            return
        names = [i.name for i in items]
        normalized = {comparable(name) for name in names}
        if len(normalized) != len(names) or '' in normalized:
            return
        if not hasattr(retrieval, 'comparison'):
            retrieval.comparison = Encoder()
            if not current():
                return
        mini = retrieval.comparison
        encoded, left = mini.features(names)
        if not current():
            return
        topics, right = retrieval.features(['passage: '+n for n in names])
        if current() and left is not None and right is not None:
            tokens = (Titles(left), Titles(right)) if left and right else ()
            return cls(items, mini, retrieval, encoded, topics, tokens)

    def rank(self, parts, current, retain=None):
        left, raw = self.mini.features(parts)
        lexical = left @ self.names.T
        if not current():
            return {}
        right, query = self.retrieval.features(['query: '+v for v in parts])
        if raw is None or query is None:
            # A clipped tail could contain a replacement or withdrawal.
            if retain is not None:
                retain.update('', None, None)
            return dict.fromkeys(parts)
        meaning = right @ self.topics.T
        results = {}
        for i, (phrase, a, b) in enumerate(zip(parts, lexical, meaning)):
            best = int(a.argmax())
            target = self.items[best]
            primary = target if distinct(a, b, best) and not target.selected else None
            if retain is None:
                results[phrase] = primary
                continue
            secondary = None
            if (not primary and self.tokens and raw and query and not target.selected
                    and best == int(b.argmax()) and any(retain.anchors) and retain.item == target):
                x, u = self.tokens[0].ranks(raw[i])
                y, v = self.tokens[1].ranks(query[i])
                if best == u == v and distinct(x, y, best):
                    secondary = target
            results[phrase] = retain.update(phrase, primary, secondary)
        return results


class TabTracker:
    """Single ASR publisher, single encoder worker and read-only decision thread."""

    def __init__(self, *, deny=None):
        self._deny = deny
        self._changed = Event()
        self._pending = (object(), ())
        self._scores = None

    def offer(self, words: str):
        """Replace pending work without waiting for either encoder."""
        chain, pair = self._pending
        if pair and words == pair[-1]:
            return
        if not words or len(words) > 600:
            self._pending = (object(), ())
        else:
            if pair and not words.startswith(pair[-1]):
                chain, pair = object(), ()
            # One predecessor survives a burst while the index is being built.
            self._pending = (chain, (*pair[-1:], words))
        self._changed.set()

    def run(self, scene, retrieval, current, wake):
        """Own all model work. Publish only bounded snapshots of resolved items."""
        try:
            index = TabIndex.create(scene, retrieval, current)
            if index is None:
                return
            previous, scores, retain = None, {}, Agreement()
            while current():
                if not self._changed.wait(.04):
                    continue
                self._changed.clear()
                chain, pair = self._pending
                if previous is not chain:
                    previous, scores = chain, {}
                    self._scores = None
                parts = [phrase for phrase in pair if phrase not in scores]
                if not parts or not current():
                    continue
                if (len(parts) == len(pair) or retain.last not in pair
                        or not all(text.startswith(retain.last) for text in parts)):
                    retain = Agreement()
                    scores.clear()
                # This lane can see speech the planner skipped while busy.
                # A rejected revision cannot seed or bridge title evidence.
                allowed = []
                for phrase in parts:
                    if self._deny and self._deny(retrieval, phrase):
                        retain, scores, allowed = Agreement(), {phrase: None}, []
                    else:
                        allowed.append(phrase)
                    if not current():
                        return
                ranked = index.rank(allowed, current, retain) if allowed else {}
                for phrase, target in ranked.items():
                    if not target or scores and scores[next(reversed(scores))] != target:
                        scores.clear()
                    scores[phrase] = target
                if not current():
                    return
                if self._pending[0] is not chain:
                    continue
                while len(scores) > 8:
                    del scores[next(iter(scores))]
                # Never mutate a dictionary observed by the decision thread.
                self._scores = (chain, scene.window, index.items, scores.copy())
                if pair == self._pending[1]:
                    wake()
        finally:
            self._scores = None
            self._pending = (object(), ())

    def match(self, scene, earlier: str, latest: str):
        """Both encoders must select the same inactive tab on both revisions."""
        pending, snapshot = self._pending, self._scores
        chain, pair = pending
        if (not snapshot or not pair or latest != pair[-1] or not earlier
                or not latest.startswith(earlier)):
            return
        suffix = latest[len(earlier):].lstrip('.,!?…:;')
        if not suffix or not suffix[0].isspace() or not any(c.isalnum() for c in suffix):
            return
        version, window, items, scores = snapshot
        if (version is not chain or scene.private or scene.incomplete
                or window != scene.window or items != scene.tabs):
            return
        winner = scores.get(earlier)
        if (winner is not None and scores.get(latest) == winner
                and pending is self._pending and snapshot is self._scores):
            return winner


def prefix(scene, memory):
    return catalog(TAB_KIND, [name for name, _ in tab_rows(scene.tabs, memory)])
