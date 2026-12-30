"""Causal, bounded frame-synchronous search on the existing RNN-T head."""
from math import exp, log1p


def merge(scores, prefix, score):
    """Sum the masses of paths which reached the same label prefix."""
    old = scores.get(prefix)
    if old is not None:
        score = max(score, old) + log1p(exp(-abs(score-old)))
    scores[prefix] = score


def best(scores, width):
    return dict(sorted(scores.items(), key=lambda p: (-p[1], p[0]))[:width])


class SharedFrames:
    """Tap a single DesktopDecoder instance. Keep the greedy state unchanged."""
    def __init__(self, desktop):
        table = desktop.stream._decoders
        self.head, self.greedy = table[desktop.head]
        self.tokenizer = self.greedy.tokenizer
        self.pending = []
        table[desktop.head] = self.head, self

    def decode(self, head, encoded, sizes, states):
        if (head is not self.head or encoded.size(0) != 1
                or encoded.size(-1) != int(sizes[0])):
            raise RuntimeError('Unexpected encoder stream')
        self.pending.append(encoded)
        return self.greedy.decode(head, encoded, sizes, states)


class Beam:
    """Each prefix owns its prediction and state *after* its last label."""
    def __init__(self, source, width):
        self.source = source
        self.head = source.head
        self.blank = source.greedy.blank_id
        self.limit = source.greedy.max_symbols
        if self.blank != self.head.decoder.blank_id or not 1 <= width < self.blank:
            raise ValueError('Unexpected blank or width')
        self.width = width
        self.scores = {(): 0.}
        self.cache = {}
        self.frames = 0

    def predict(self, prefixes):
        import torch
        if not self.cache:
            self.cache[()] = self.head.decoder.predict(None, None)
        missing = [p for p in prefixes if p not in self.cache]
        if missing:
            previous = [self.cache[p[:-1]][1] for p in missing]
            state = tuple(torch.cat(tensors, dim=1) for tensors in zip(*previous))
            labels = torch.tensor([[p[-1]] for p in missing], dtype=torch.long)
            predicted, hidden = self.head.decoder.predict(labels, state, batch_size=len(missing))
            for i, prefix in enumerate(missing):
                self.cache[prefix] = predicted[i:i+1], tuple(t[:, i:i+1] for t in hidden)
        return torch.cat([self.cache[p][0] for p in prefixes])

    def advance(self, frame):
        active = self.scores
        finished = {}
        for depth in range(self.limit+1):
            prefixes = list(active)
            prediction = self.predict(prefixes)
            features = frame.expand(len(prefixes), 1, -1).contiguous()
            probs = self.head.joint.joint(features, prediction)[:, 0, 0, :]
            if probs.shape[-1] != self.blank+1:
                raise RuntimeError('Unexpected joiner classes')
            # A blank consumes the frame without changing the prediction.
            for p, score in zip(prefixes, probs[:, self.blank].tolist()):
                merge(finished, p, active[p]+score)
            if depth == self.limit:
                break
            labels = probs[:, :self.blank].topk(self.width, dim=1)
            children = {}
            for p, values, symbols in zip(prefixes, labels.values.tolist(), labels.indices.tolist()):
                for value, label in zip(values, symbols):
                    children[p+(label,)] = active[p]+value
            # Prune after each symbol expansion. A retained blank can
            # still receive mass from another alignment of the same text.
            active = best(children, self.width)
            if len(finished) >= self.width:
                cutoff = min(best(finished, self.width).values())
                active = {p: v for p, v in active.items() if v >= cutoff or p in finished}
            if not active:
                break
        self.scores = best(finished, self.width)
        self.cache = {p: self.cache[p] for p in self.scores}
        self.frames += 1

    def consume(self):
        import torch
        with torch.inference_mode():
            for chunk in self.source.pending:
                for frame in chunk[0].transpose(0, 1):
                    self.advance(frame)
            self.source.pending.clear()
        # Merge identical surface strings after the acoustic search, not
        # before. Distinct token histories can have different predictions.
        texts = {}
        for prefix, score in self.scores.items():
            text = self.source.tokenizer.decode(list(prefix)).rstrip('�').strip()
            merge(texts, text, score)
        return list(best(texts, self.width).items())
