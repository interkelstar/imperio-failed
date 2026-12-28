"""Per-gesture, read-only tab ranking. No UIA objects and no effect permissions."""
from dataclasses import dataclass
from threading import Event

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
        import numpy as np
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


@dataclass
class TabIndex:
    items: tuple
    mini: object
    retrieval: object
    names: object
    topics: object

    @classmethod
    def create(cls, scene, retrieval, current):
        items = scene.tabs
        if not current() or not 2 <= len(items) <= 24 or scene.incomplete or scene.private:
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
        encoded = mini.encode(names)
        if not current():
            return
        topics = retrieval.encode(['passage: '+n for n in names])
        if current():
            return cls(items, mini, retrieval, encoded, topics)

    def rank(self, parts, current):
        lexical = self.mini.encode(parts) @ self.names.T
        if not current():
            return {}
        meaning = self.retrieval.encode(['query: '+v for v in parts]) @ self.topics.T
        results = {}
        for phrase, a, b in zip(parts, lexical, meaning):
            best = int(a.argmax())
            confident = clear_winner(a, best, .40, .12) and (
                clear_winner(b, best, .84, .04)
                or clear_winner(a, best, .55, .25) and clear_winner(b, best, .80, .03))
            results[phrase] = self.items[best] if confident and not self.items[best].selected else None
        return results


class TabTracker:
    """Single ASR publisher, single encoder worker and read-only decision thread."""

    def __init__(self):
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
            previous, scores = None, {}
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
                scores.update(index.rank(parts, current))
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
