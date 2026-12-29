"""NumPy-only agreement test for an outstanding information request.

The two rows in veto.npy are flat and linked, in that order. The link loss
affects the trained features but the arc, scope and movement outputs have no
vote. Each model needs both the global question flag and a question word.
"""
import hashlib
import io
import math
from pathlib import Path

import numpy as np


MODELS = ('flat', 'linked')
WIDTH = 384
QUESTION = 3
LAYOUT = (
    ('mean', (WIDTH,)), ('std', (WIDTH,)),
    ('project.1.weight', (64, WIDTH)), ('project.1.bias', (64,)),
    ('word.0.weight', (64, 192)), ('word.0.bias', (64,)),
    ('roles.weight', (5, 64)), ('roles.bias', (5,)),
    ('needs.weight', (1, 128)), ('needs.bias', (1,)),
)
SHAPE = (len(MODELS), sum(math.prod(shape) for _, shape in LAYOUT))
F32 = np.dtype('<f4')
SIZE = math.prod(SHAPE) * F32.itemsize


def _unpack(row):
    start = 0
    result = {}
    for name, shape in LAYOUT:
        end = start + math.prod(shape)
        result[name] = row[start:end].reshape(shape)
        start = end
    if np.any(result['std'] < np.float32(1e-4)):
        raise ValueError('Invalid feature scale')
    return result


def _words(retrieval, text):
    # Match arcs/material.tokens in unannotated mode, including case folding
    # after word segmentation. Never interpret markup in a transcript.
    if not isinstance(text, str) or not text or len(text) > 16384:
        raise ValueError('Invalid speech input')
    words = ''.join(c.casefold() if c.isalnum() else ' ' for c in text).split()
    if not words or len(words) > 128:
        raise ValueError('Missing or oversized word sequence')
    normalized = ' '.join(words)
    row, = retrieval.tokens.encode_batch([normalized])
    if row.overflowing:
        raise ValueError('Truncated speech tokens')
    _, vectors = retrieval.features([normalized])
    if vectors is None or len(vectors) != 1:
        raise ValueError('Missing token features')
    values = vectors[0]
    offsets = row.offsets
    if (values.dtype != F32 or values.shape != (len(offsets), WIDTH)
            or not np.isfinite(values).all()):
        raise ValueError('Invalid E5 token features')
    result = []
    start = 0
    for word in words:
        end = start + len(word)
        part = [i for i, (l, r) in enumerate(offsets) if l != r and l < end and start < r]
        if not part:
            raise ValueError('Unaligned speech token')
        result.append(values[part].mean(0))
        start = end + 1
    return np.stack(result)


def _gelu(x):
    # Relations uses the erf version of GELU, not the tanh approximation.
    erf = np.fromiter(map(math.erf, (x / np.float32(math.sqrt(2))).flat),
                      dtype=F32, count=x.size).reshape(x.shape)
    return (x * np.float32(.5)) * (1 + erf)


def _vote(weights, x):
    def linear(name, a):
        return a @ weights[name + '.weight'].T + weights[name + '.bias']

    a = _gelu(linear('project.1', (x - weights['mean']) / weights['std']))
    ctx = np.pad(a, ((1, 1), (0, 0)))
    z = _gelu(linear('word.0', np.concatenate((ctx[:-2], a, ctx[2:]), axis=1)))
    pooled = np.concatenate((z.mean(0), z.max(0)))
    roles = linear('roles', z)
    logit = linear('needs', pooled)[0]
    if not np.isfinite(roles).all() or not np.isfinite(logit):
        raise ValueError('Invalid veto outputs')
    # Saturation at negative logits is an ordinary sigmoid result.
    with np.errstate(over='ignore'):
        p = np.float32(1) / (np.float32(1) + np.exp(-logit))
    return roles.argmax(-1).tolist(), float(p)


class Veto:
    def __init__(self, models):
        self._models = models

    @classmethod
    def load(cls, path, sha256):
        """Check the caller's independent pin on the same bytes we decode."""
        with Path(path).open('rb') as f:
            data = f.read(SIZE + 513)
        if (len(data) > SIZE + 512 or not isinstance(sha256, str)
                or hashlib.sha256(data).hexdigest() != sha256.lower()):
            raise ValueError('Veto artifact hash or size mismatch')
        # Accept only a bounded numeric .npy v1 payload. No archives,
        # object deserialization, inferred allocations or trailing data.
        with io.BytesIO(data) as stream:
            if np.lib.format.read_magic(stream) != (1, 0):
                raise ValueError('Unsupported veto file version')
            shape, fortran, dtype = np.lib.format.read_array_header_1_0(stream, max_header_size=256)
            offset = stream.tell()
        if shape != SHAPE or fortran or dtype != F32 or len(data) != offset + SIZE:
            raise ValueError('Invalid veto layout')
        weights = np.frombuffer(data, dtype=F32, offset=offset).reshape(SHAPE)
        if not np.isfinite(weights).all():
            raise ValueError('Invalid veto weights')
        return cls(tuple(_unpack(row) for row in weights))

    def _votes(self, words):
        with np.errstate(over='raise', invalid='raise', divide='raise', under='ignore'):
            return tuple(_vote(weights, words) for weights in self._models)

    def predict(self, retrieval, text):
        """Return a veto only on strict agreement. Failure to score raises."""
        votes = self._votes(_words(retrieval, text))
        return len(votes) == 2 and all(p >= .5 and QUESTION in roles for roles, p in votes)
