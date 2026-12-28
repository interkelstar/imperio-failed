"""Per-gesture, read-only tab ranking. No UIA objects and no effect permissions."""
from dataclasses import dataclass

from desk_ground import tab_rows, catalog, TAB_KIND
from next_relevance import Encoder, clear_winner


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
        if len(set(names)) != len(names) or not all(names):
            return
        if not hasattr(retrieval, 'comparison'):
            retrieval.comparison = Encoder()
        mini = retrieval.comparison
        encoded = mini.encode(names)
        if current():
            return cls(items, mini, retrieval, encoded,
                       retrieval.encode(['passage: '+n for n in names]))

    def early_match(self, scene, phrase, latest):
        if self.items != scene.tabs:
            return
        # The two encoders need to agree across the growing phrase and the
        # current utterance. Do not rank order or adjacency by similarity.
        parts = list(dict.fromkeys([phrase, latest]))
        lexical = self.mini.encode(parts) @ self.names.T
        meaning = self.retrieval.encode(['query: '+v for v in parts]) @ self.topics.T
        best = int(lexical[0].argmax())
        if self.items[best].selected:
            return
        for a, b in zip(lexical, meaning):
            if not (clear_winner(a, best, .40, .12) and (clear_winner(b, best, .84, .04)
                    or clear_winner(a, best, .55, .25) and clear_winner(b, best, .80, .03))):
                return
        return self.items[best]


def prefix(scene, memory):
    return catalog(TAB_KIND, [name for name, _ in tab_rows(scene.tabs, memory)])
