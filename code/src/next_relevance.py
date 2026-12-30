"""Local multilingual encoders. No translation stack or cross-activation cache."""
from pathlib import Path

import numpy as np


class Encoder:
    def __init__(self, e5=False):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(__file__).resolve().parents[1] / '.local' / ('next-e5' if e5 else 'labels')
        self.tokens = Tokenizer.from_file(str(root / 'tokenizer.json'))
        self.tokens.enable_padding(pad_id=self.tokens.token_to_id('<pad>'), pad_token='<pad>')
        self.tokens.enable_truncation(max_length=128 if e5 else 64)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')
        weights = 'model.onnx' if e5 else 'onnx/model_quint8_avx2.onnx'
        self.model = ort.InferenceSession(str(root / weights), options,
                                          providers=['CPUExecutionProvider'])

    def encode(self, texts):
        return self.features(texts, tokens=False)[0]

    def features(self, texts, *, tokens=True):
        """Return optional per-input vectors to the caller, never cache them here."""
        items = self.tokens.encode_batch(texts)
        mask = np.array([t.attention_mask for t in items], dtype=np.int64)
        inputs = {
            'input_ids': np.array([t.ids for t in items], dtype=np.int64),
            'attention_mask': mask,
            'token_type_ids': np.array([t.type_ids for t in items], dtype=np.int64),
        }
        hidden = self.model.run(None, {k.name: inputs[k.name] for k in self.model.get_inputs()})[0]
        pooled = (hidden * mask[:, :, None]).sum(axis=1)
        means = pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-8)
        if not tokens or any(t.overflowing for t in items):
            return means, None
        return means, tuple(v[:n] for v, n in zip(hidden, mask.sum(axis=1)))


class Retrieval(Encoder):
    def __init__(self):
        super().__init__(e5=True)

    def scores(self, speech, names):
        unit = self.encode(['query: ' + speech] + ['passage: ' + n for n in names])
        return unit[1:] @ unit[0]


def clear_winner(scores, index, floor, margin):
    return scores[index] >= floor and all(
        score <= scores[index] - margin for i, score in enumerate(scores) if i != index)
