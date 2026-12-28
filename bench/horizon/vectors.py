"""Frozen CPU encoders and two independent speech spans. No remote model loader."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from corpus import examples
from replay import ROOT


def verified(asset):
    pins = json.loads((ROOT / 'packaging/weights.json').read_text(encoding='utf8'))
    path = ROOT / '.local' / asset
    with path.open('rb') as f:
        if file_digest(f, 'sha256').hexdigest() != pins[asset]:
            raise ValueError(f'Unexpected model asset {asset}')
    return path


class Encoder:
    def __init__(self, base, weights, limit):
        self.tokens = Tokenizer.from_file(str(verified(base + '/tokenizer.json')))
        self.tokens.enable_padding(pad_id=self.tokens.token_to_id('<pad>'), pad_token='<pad>')
        self.tokens.enable_truncation(max_length=limit)
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')
        options.add_session_config_entry('session.inter_op.allow_spinning', '0')
        self.model = ort.InferenceSession(str(verified(base + '/' + weights)), options,
                                          providers=['CPUExecutionProvider'])
        self.names = {x.name for x in self.model.get_inputs()}

    def run(self, texts):
        rows = self.tokens.encode_batch(texts)
        if any(row.overflowing for row in rows):
            raise OverflowError('Truncated input')
        inputs = {key: np.asarray([getattr(row, field) for row in rows], dtype=np.int64)
                  for key, field in [('input_ids', 'ids'), ('attention_mask', 'attention_mask'),
                                     ('token_type_ids', 'type_ids')] if key in self.names}
        matrix = self.model.run(None, inputs)[0]
        if not np.isfinite(matrix).all():
            raise ValueError('Nonfinite hidden state')
        return rows, tuple(hidden[:sum(row.attention_mask)] for hidden, row in zip(matrix, rows))

    def features(self, texts):
        _, matrix = self.run(texts)
        means = np.stack([r.mean(0) for r in matrix])
        return means / np.maximum(np.linalg.norm(means, axis=1, keepdims=True), 1e-8), matrix

    def speech(self, text):
        rows, matrix = self.run([text])
        offsets = rows[0].offsets
        # Group lexical pieces by whitespace token. No vocabulary or title
        # enters the fit. Do not retain speech embeddings across observations.
        result = []
        for word in re.finditer(r'\S+', text):
            pieces = [i for i, (start, end) in enumerate(offsets)
                      if end > word.start() and start < word.end() and start != end]
            if not pieces:
                raise OverflowError('Unrepresented word')
            result.append(matrix[0][pieces].mean(0))
        return np.stack(result)


def load():
    src = ROOT / 'src'
    digest = sha256((src / 'desk_speaker.py').read_text(encoding='utf8').encode()).hexdigest()
    if digest != '8ed78fc8c04a18ebc71f6ef7e3e3615f275cae5bec01b6142d2bb6b0c50a10bc':
        raise ValueError('Unexpected speaker guard')
    sys.path.insert(0, str(src))
    try:
        from desk_speaker import indirect
    finally:
        sys.path.pop(0)
    return (Encoder('next-e5', 'model.onnx', 128),
            Encoder('labels', 'onnx/model_quint8_avx2.onnx', 64), indirect)


def request(tokens):
    return np.concatenate([tokens.mean(0), tokens[0], tokens[-1],
                           tokens[:max(1, len(tokens)//2)].mean(0)])


def dependency(tokens, index):
    # The right side must be a personal request relying on the first result.
    before, after = tokens[:index], tokens[index:]
    return np.concatenate([tokens.mean(0), before.mean(0), after.mean(0), tokens[0],
                           before[-1], after[0], after[-1], after[len(after)//2:].mean(0)])


class Ridge:
    def __init__(self, samples):
        train = [(x, y) for split, x, y in samples if split == 'train']
        x = np.stack([row for row, _ in train]).astype('d')
        y = np.array([label for _, label in train], dtype='d')
        self.center = x.mean(axis=0)
        x -= self.center
        self.scale = np.sqrt((x*x).sum() / len(x))
        x /= self.scale
        # Square loss, equal aggregate class weights, fixed regularization.
        penalty = np.where(y > 0, (y > 0).mean(), (y < 0).mean())
        a = np.linalg.solve(x@x.T + np.diag(.2 * penalty), y)
        self.w = (a @ x) / self.scale
        self.bias = -(self.center @ self.w)
        self.cut = max([0.] + [self(row) for split, row, label in samples
                              if split == 'cal' and label < 0])
        self.audit = {}
        for label in (-1, 1):
            values = [self(row) for split, row, y in samples if split == 'cal' and y == label]
            self.audit[str(label)] = [sum(v > self.cut for v in values), len(values)]
        if not np.isfinite(self.w).all() or not np.isfinite(self.bias + self.cut):
            raise ValueError('Bad fit')

    def __call__(self, x):
        return float(self.w @ x + self.bias)


def fit(encoder):
    visits, links = [], []
    for split, visit, early, full, reject, other, indirect in examples():
        for text, y in ((visit, 1), (indirect, -1)):
            visits.append((split, request(encoder.speech(text)), y))
        for left, right, y in ((visit, early, 1), (visit, full, 1),
                               (visit, reject, -1), (visit, other, -1),
                               (indirect, full, -1), (visit, full + ' ' + reject, -1)):
            n = len(left.split())
            matrix = encoder.speech(left + ' ' + right)
            links.append((split, dependency(matrix, n), y))
    return Ridge(visits), Ridge(links)


class Catalog:
    """All alternatives, including the active tab. Each encoder can veto."""
    def __init__(self, mini, e5, titles, distinct):
        clean = [normalize(t) for t in titles]
        if not 2 <= len(clean) <= 24 or not all(clean) or len(set(clean)) != len(clean):
            raise OverflowError('Ambiguous catalog')
        self.mini, self.e5, self.distinct = mini, e5, distinct
        self.names = mini.features(clean)[0]
        self.topics = e5.features(['passage: '+n for n in clean])[0]

    def match(self, parts):
        names = [normalize(part) for part in parts]
        left = self.mini.features(names)[0] @ self.names.T
        right = self.e5.features(['query: '+name for name in names])[0] @ self.topics.T
        winners = set()
        for a,b in zip(left, right, strict=True):
            i = int(a.argmax())
            if i == int(b.argmax()) and self.distinct(a, b, i):
                winners.add(i)
        return winners


def normalize(text):
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in text.casefold()).split())
