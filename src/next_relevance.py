"""Local retrieval over one observed set, with no cross-request state."""
from pathlib import Path

import numpy as np


class Retrieval:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(__file__).resolve().parents[1] / '.local' / 'next-e5'
        self.tokens = Tokenizer.from_file(str(root / 'tokenizer.json'))
        self.tokens.enable_padding(pad_id=self.tokens.token_to_id('<pad>'), pad_token='<pad>')
        self.tokens.enable_truncation(max_length=128)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')
        self.model = ort.InferenceSession(str(root / 'model.onnx'), options,
                                          providers=['CPUExecutionProvider'])

    def scores(self, speech, names):
        items = self.tokens.encode_batch(['query: ' + speech] + ['passage: ' + n for n in names])
        mask = np.array([t.attention_mask for t in items], dtype=np.int64)
        hidden = self.model.run(None, {
            'input_ids': np.array([t.ids for t in items], dtype=np.int64),
            'attention_mask': mask,
            'token_type_ids': np.array([t.type_ids for t in items], dtype=np.int64),
        })[0]
        pooled = (hidden * mask[:, :, None]).sum(axis=1)
        unit = pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-8)
        return unit[1:] @ unit[0]


def clear_winner(scores, index, floor, margin):
    return scores[index] >= floor and all(
        score <= scores[index] - margin for i, score in enumerate(scores) if i != index)
