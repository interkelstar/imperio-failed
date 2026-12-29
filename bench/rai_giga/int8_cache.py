"""Reversible per-instance changes for a single-owner CPU speech experiment."""
from contextlib import ExitStack, contextmanager
from unittest.mock import patch


class SharedGeometry:
    """Give the existing streaming code a dictionary scoped to one chunk."""
    def __init__(self, encoder):
        self.forward = encoder._forward_chunk
        self.stream = encoder._stream_layer
        self.current = None

    def chunk(self, x, encoded_len, state, lang_embedding=None):
        assert self.current is None and not x.is_cuda and tuple(x.shape) == (1, 4, 768)
        assert type(state.position) is int and state.position >= 0 and state.position % 4 == 0
        assert (state.chunk_size, state.left_context, state.valid) == (4, 32, None)
        assert lang_embedding is None
        tables = {}
        self.current = state, tables
        try:
            output = self.forward(x, encoded_len, state, lang_embedding)
            past = min(32, state.position)
            assert tables.keys() == {(1, past, 32), (2, past // 2, 32)}
            return output
        finally:
            self.current = None
            tables.clear()

    def layer(self, layer, x, cache, state, ds, valid, geometry=None):
        assert geometry is None and self.current is not None and self.current[0] is state
        return self.stream(layer, x, cache, state, ds, valid, self.current[1])


def scaled(torch, proj):
    """Perform the same FP32 multiplication once, keeping the transpose a view."""
    source, scale = proj.weight, proj.weight_scale
    version = source._version
    assert source.device.type == 'cpu' and source.dtype == torch.float32 and not proj.training
    with torch.inference_mode():
        weight = source * scale
        assert torch.isfinite(weight).all()

    def project(x, transpose=False):
        assert torch.is_inference_mode_enabled() and not proj.training
        assert source is proj.weight and source._version == version and proj.weight_scale == scale
        return torch.nn.functional.linear(x, weight.t() if transpose else weight, None)

    return project


@contextmanager
def applied(model, mode):
    """No mutation of parameters, provider classes, files or registered buffers."""
    import torch
    import modeling_gigaam as mg

    encoder = model.encoder
    stacks = encoder.encoder.encoders
    assert mode in ('A', 'G', 'P', 'B')
    assert not model.training and not encoder.training and torch.get_num_threads() == 2
    assert type(encoder) is mg.ZapformerEncoder and encoder.language_film is None
    assert tuple(encoder.downsampling_factor) == (1, 2, 1)
    assert [len(s.layers) for s in stacks] == [4, 11, 4]
    assert all(type(s.proj) is mg.OrthogonalLinear for s in stacks)
    assert [tuple(s.proj.weight.shape) for s in stacks] == [(768, 768), (1024, 1536), (768, 768)]
    with ExitStack() as edits:
        shared = None
        if mode in ('G', 'B'):
            shared = SharedGeometry(encoder)
            edits.enter_context(patch.object(encoder, '_forward_chunk', shared.chunk))
            edits.enter_context(patch.object(encoder, '_stream_layer', shared.layer))
        if mode in ('P', 'B'):
            for stack in stacks:
                edits.enter_context(patch.object(stack.proj, 'forward', scaled(torch, stack.proj)))
        try:
            yield
        finally:
            assert shared is None or shared.current is None


def inert():
    """Check that no dictionary can span a failure, a second block or a nested call."""
    from types import SimpleNamespace

    frame = SimpleNamespace(is_cuda=False, shape=(1, 4, 768))
    state = SimpleNamespace(position=0, chunk_size=4, left_context=32, valid=None)
    seen = []

    def layer(_, x, cache, current, ds, valid, geometry):
        if not seen or seen[-1] is not geometry:
            assert not geometry
            seen.append(geometry)
        geometry[ds, min(current.position, 32)//ds, 32] = 1

    def forward(x, length, current, lang):
        if length == 1:
            return shared.chunk(x, 4, current)
        for ds in [1]*4 + [2]*11 + [1]*4:
            shared.layer(None, x, None, current, ds, None)
        if length == 2:
            raise InterruptedError
        return length

    shared = SharedGeometry(SimpleNamespace(_forward_chunk=forward, _stream_layer=layer))
    for length, error in ((1, AssertionError), (2, InterruptedError)):
        try:
            shared.chunk(frame, length, state)
        except error:
            assert shared.current is None
        else:
            raise AssertionError('Expected failure')
    for pos in range(0, 68, 4):
        state.position = pos
        assert shared.chunk(frame, 4, state) == 4 and shared.current is None
    assert len(seen) == 18 and all(not table for table in seen)
