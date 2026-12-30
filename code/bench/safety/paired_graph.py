"""Expose the last-layer CLS of the pinned MiniLMv2 ONNX in memory only."""
from mmap import mmap, ACCESS_READ


CLS = '/classifier/Gather_output_0'
WIDTH = 384


def varint(value):
    if not 0 <= value < 2**32:
        raise ValueError('Unexpected protobuf size')
    buf = bytearray()
    while value >= 128:
        buf.append(128 | (value & 127))
        value >>= 7
    buf.append(value)
    return bytes(buf)


def field(number, data):
    return varint(8*number+2)+varint(len(data))+data


def expose(model):
    """Only for assets.verify('mini'). No generic graph conversion or new ops.

    The pinned PyTorch export has a single length-delimited GraphProto
    between its producer and opset fields. Add a GraphProto.output pointing
    at the existing Gather(axis=1, index=0) from layer 5's final LayerNorm.
    Leave the original NLI logits and the complete graph intact.
    """
    prefix = b'\x08\x06'+field(2, b'pytorch')+field(3, b'2.1.2')+b'\x3a'
    suffix = field(8, b'\x10\x0b')
    start = len(prefix)
    while start < len(prefix)+5 and model[start] & 128:
        start += 1
    start += 1
    end = len(model)-len(suffix)
    if model[:start] != prefix+varint(end-start) or model[end:] != suffix:
        raise ValueError('Unexpected pinned model layout')
    # ValueInfoProto: float[batch_size,384].
    shape = field(1, field(2, b'batch_size')) + field(1, b'\x08'+varint(WIDTH))
    tensor = b'\x08\x01'+field(2, shape)
    extra = field(12, field(1, CLS.encode('ascii'))+field(2, field(1, tensor)))
    with memoryview(model)[start:end] as graph:
        return b''.join((prefix, varint(len(graph)+len(extra)), graph, extra, suffix))


class Encoder:
    def __init__(self, directory):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(directory/'tokenizer.json'))
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
        with (directory/'model.onnx').open('rb') as stream:
            with mmap(stream.fileno(), 0, access=ACCESS_READ) as graph:
                payload = expose(graph)
        self.session = ort.InferenceSession(payload, opts, providers=['CPUExecutionProvider'])
        outputs = {o.name: o.shape for o in self.session.get_outputs()}
        if outputs[CLS][-1] != WIDTH or outputs['logits'][-1] != 3:
            raise ValueError('Unexpected output shapes')

    def __call__(self, words, anchor=None):
        import numpy as np

        encoded = self.tokenizer.encode(words, anchor)
        if len(encoded.ids) > 512 or encoded.overflowing:
            raise ValueError('Unexpected truncation')
        batch = dict(input_ids=np.asarray([encoded.ids], dtype=np.int64),
                     attention_mask=np.asarray([encoded.attention_mask], dtype=np.int64))
        hidden, logits = self.session.run([CLS, 'logits'], batch)
        if (hidden.shape != (1, WIDTH) or logits.shape != (1, 3) or
                not np.isfinite(hidden).all() or not np.isfinite(logits).all()):
            raise ValueError('Invalid encoder output')
        probs = np.exp(logits[0]-logits.max())
        # id2label[0] = entailment, fixed by the verified config.
        return hidden[0].astype(np.float64), float(probs[0]/probs.sum())
