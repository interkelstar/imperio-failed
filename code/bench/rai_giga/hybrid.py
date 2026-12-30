"""Reversible adapter for the single-owner desktop INT8 research child.

Use one install(model, remote) context per worker traversal, starting
before its first stream. The callback owns transport identity, timeouts
and all eleven middle caches. None runs the adapted path entirely on CPU.
"""
from contextlib import contextmanager
from math import isfinite
from pathlib import Path
import sys
from threading import get_ident
from unittest.mock import patch
from weakref import ref

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import middle
finally:
    sys.path.pop(0)


def require(value):
    if not value:
        raise RuntimeError('Invalid hybrid stream')


def exchange(remote, generation, index, valid, data):
    """Unframed, contiguous little-endian FP32. Never retry a failed call."""
    def floats(blob):
        require(type(blob) is bytes and len(blob) == middle.FRAME)
        values = memoryview(blob).cast('f')
        require(all(map(isfinite, values)))
        return values

    require(sys.byteorder == 'little' and middle.FRAME == 12288)
    require(type(generation) is int and 1 <= generation < 2**32)
    require(type(index) is int and 0 <= index < 2**32)
    require(type(valid) is int and 1 <= valid <= 4)
    require(not any(floats(data)[valid*768:]))
    reply = remote(generation, index, valid, data)
    floats(reply)
    return reply


class Cpu:
    def __init__(self, encoder, torch):
        self.encoder = encoder
        self.torch = torch

    def check_frame(self, x):
        require(x.device.type == 'cpu' and x.dtype == self.torch.float32
                and tuple(x.shape) == middle.INPUTS['frame'])

    def mask(self, x, lengths):
        t = self.torch
        require(t.is_inference_mode_enabled() and not self.encoder.training)
        self.check_frame(x)
        require(lengths.device.type == 'cpu' and lengths.dtype == t.long and tuple(lengths.shape) == (1,))
        return int(lengths[0]), t.arange(4, device=x.device)[None] < lengths[:, None]

    def local(self, stack, offset, ds, state, x, mask):
        # Preserve provider iteration, projection and residual arithmetic.
        original = x.reshape(1, -1, 768*ds)
        x = stack.proj(original)
        bypass = stack.residual_scales[0] * x
        x = stack.input_scale * x
        for i, layer in enumerate(stack.layers):
            x = self.encoder._stream_layer(layer, x, state.layers[offset+i], state, ds,
                                           mask[:, ::ds], None)
            bypass = bypass + stack.residual_scales[i+1] * x
        return (original + stack.proj(bypass, transpose=True)).reshape(1, 4, 768)

    def pack(self, x, mask):
        self.check_frame(x)
        return (x * mask.unsqueeze(-1)).detach().contiguous().numpy().tobytes()

    def unpack(self, data):
        # Own writable storage independent of the peer and its next reply.
        return self.torch.frombuffer(bytearray(data), dtype=self.torch.float32).reshape(1, 4, 768)


class Bridge:
    def __init__(self, encoder, cpu, remote):
        self.encoder, self.cpu, self.remote = encoder, cpu, remote
        self.original = encoder._forward_chunk
        self.forward = encoder._stream_forward
        self.owner = get_ident()
        self.generation = self.calls = self.index = 0
        self.previous = self.active = None
        self.failed = self.finished = self.consumed = False

    def stream(self, signal, lengths, state, final, lang_embedding=None):
        require(not self.failed and self.active is None and get_ident() == self.owner)
        self.active, self.consumed, self.final = state, False, final
        try:
            require(state is not None and type(final) is bool and lang_embedding is None)
            result = self.forward(signal, lengths, state, final, lang_embedding)
            if self.consumed:
                require(state.position == self.end)
            return result
        except BaseException:
            # Layer caches or peer history may already have advanced.
            self.failed = True
            raise
        finally:
            self.active = None

    def chunk(self, x, encoded_len, state, lang_embedding=None):
        if self.active is None:
            # Batch/export paths do not call _stream_forward. A bidirectional
            # rescore normally never even reaches _forward_chunk.
            require(state.pending is None)
            return self.original(x, encoded_len, state, lang_embedding)
        require(not self.consumed and get_ident() == self.owner and self.active is state)
        self.consumed = True
        position = state.position
        require(type(position) is int and position >= 0 and not position % 4)
        require((state.chunk_size, state.left_context, state.valid) == (4, 32, None))
        require(lang_embedding is None and len(state.layers) == 19)
        valid, mask = self.cpu.mask(x, encoded_len)
        require(type(valid) is int and 1 <= valid <= 4 and (valid == 4 or self.final))
        if position == 0:
            require(self.previous is None or self.previous() is not state)
            require(all(layer.query is None and layer.value is None for layer in state.layers))
            self.generation += 1
            self.index = 0
            self.previous = ref(state)
        else:
            require(self.previous is not None and self.previous() is state and not self.finished)
        require(position == self.index*4)
        first, mid, last = self.encoder.encoder.encoders
        x = self.cpu.local(first, 0, 1, state, x, mask)
        if self.remote is None:
            x = self.cpu.local(mid, 4, 2, state, x * mask.unsqueeze(-1), mask)
        else:
            require(all(l.query is None and l.value is None for l in state.layers[4:15]))
            data = self.cpu.pack(x, mask)
            out = exchange(self.remote, self.generation, self.index, valid, data)
            require(self.active is state and state.position == position)
            x = self.cpu.unpack(out)
        x = self.cpu.local(last, 15, 1, state, x, mask)
        x = self.encoder.encoder.out_norm(x)
        self.cpu.check_frame(x)
        self.end, self.finished = position + valid, self.final
        self.index += 1
        self.calls += 1
        return x


@contextmanager
def attach(bridge):
    encoder = bridge.encoder
    require('_stream_forward' not in vars(encoder) and '_forward_chunk' not in vars(encoder))
    with patch.object(encoder, '_stream_forward', bridge.stream), \
            patch.object(encoder, '_forward_chunk', bridge.chunk):
        yield bridge
        require(not bridge.failed and bridge.active is None)


@contextmanager
def install(model, remote=None):
    """Patch one loaded model instance. An exception invalidates the traversal."""
    import torch
    import modeling_gigaam as mg
    from torch.ao.nn.quantized.dynamic import Linear

    encoder = model.encoder
    stacks = encoder.encoder.encoders
    require(remote is None or callable(remote))
    require(not model.training and not encoder.training and torch.get_num_threads() == 2)
    require(type(encoder) is mg.ZapformerEncoder and encoder.language_film is None)
    require(encoder.frame_shift_ms == 40 and encoder.subsampling_factor == 4)
    require(tuple(encoder.downsampling_factor) == (1, 2, 1))
    require([len(s.layers) for s in stacks] == [4, 11, 4])
    require(all(type(s.proj) is mg.OrthogonalLinear and not s.proj.training for s in stacks))
    require([tuple(s.proj.weight.shape) for s in stacks] == [(768,768), (1024,1536), (768,768)])
    require(all(any(isinstance(m, Linear) for m in stack.modules()) for stack in stacks))
    with attach(Bridge(encoder, Cpu(encoder, torch), remote)) as bridge:
        yield bridge


def inert():
    """Exercise routing, ownership, terminal tails and failure cleanup with doubles."""
    from struct import pack, unpack_from
    from types import SimpleNamespace

    class State:
        position, chunk_size, left_context, valid, pending = 0, 4, 32, None, None

        def __init__(self):
            self.layers = [SimpleNamespace(query=None, value=None) for _ in range(19)]

    class Encoder:
        encoder = SimpleNamespace(encoders=['first', 'middle', 'last'], out_norm=lambda x: x+1)

        def _stream_forward(self, x, n, state, final, lang):
            if not n:
                return None
            state.pending = True
            value = self._forward_chunk(x, n, state, lang)
            state.position += n
            return value

        def _forward_chunk(self, x, n, state, lang=None):
            return x+7

    local, peer = [], []

    class Double:
        def mask(self, x, length):
            return length, self

        def unsqueeze(self, dim):
            return 1

        def local(self, stack, offset, ds, state, x, mask):
            require((stack, offset, ds) in (('first', 0, 1), ('middle', 4, 2), ('last', 15, 1)))
            local.append(stack)
            state.layers[offset].query = True
            return x+ds+(offset == 4)*2

        def pack(self, x, mask):
            return pack('<f', x)+bytes(middle.FRAME-4)

        def unpack(self, data):
            return unpack_from('<f', data)[0]

        def check_frame(self, x):
            require(isfinite(x))

    def remote(generation, index, valid, data):
        require(data == cpu.pack(11, None))
        peer.append((generation, index, valid))
        return cpu.pack(15, None)

    def rejects(fn):
        try:
            fn()
        except RuntimeError:
            return
        raise AssertionError('Malformed or stale input accepted')

    cpu, encoder = Double(), Encoder()
    before = encoder._forward_chunk, encoder._stream_forward
    require(encoder._forward_chunk(10, 4, State()) == 17)
    for mode in (None, remote):
        local.clear()
        with attach(Bridge(encoder, cpu, mode)) as bridge:
            require(encoder._forward_chunk(10, 4, State()) == 17 and not local)
            for tail in (1, 2, 3, 4):
                state = State()
                require(encoder._stream_forward(10, 0, state, False) is None)
                for n, final in ((4, False), (tail, True)):
                    require(encoder._stream_forward(10, n, state, final) == 17)
            require(local == (['first', 'last'] if mode else ['first', 'middle', 'last'])*8)
            require(bridge.calls == 8 and bridge.generation == 4 and bridge.index == 2)
        require(before == (encoder._forward_chunk, encoder._stream_forward))
    require(peer == [(tail, i, 4 if not i else tail) for tail in range(1,5) for i in range(2)])
    for bad in (b'', bytearray(middle.FRAME), bytes(middle.FRAME+1),
                cpu.pack(float('nan'), None), cpu.pack(float('inf'), None)):
        rejects(lambda: exchange(lambda *args: bad, 1, 0, 4, bytes(middle.FRAME)))
    rejects(lambda: exchange(remote, 1, 0, 2, bytes(768*8)+bytes([1])+bytes(768*8-1)))
    rejects(lambda: exchange(remote, True, 0, 4, bytes(middle.FRAME)))

    def broken(mode):
        state = State()
        callback = remote if mode != 'failure' else lambda *args: b''
        with attach(Bridge(encoder, cpu, callback)):
            encoder._stream_forward(10, 4, state, mode == 'terminal')
            if mode == 'skip':
                state.position += 4
            elif mode == 'stale':
                encoder._stream_forward(10, 4, State(), False)
            encoder._stream_forward(10, 2 if mode == 'short' else 4, state, False)

    for mode in ('skip', 'stale', 'failure', 'terminal', 'short'):
        rejects(lambda: broken(mode))
        require(before == (encoder._forward_chunk, encoder._stream_forward))


if __name__ == '__main__':
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.argv[1:] == ['--check'])
    inert()
    require(not {'torch', 'numpy', 'modeling_gigaam', 'onnxruntime'} & sys.modules.keys())
    print('Hybrid routing and wire doubles passed')
