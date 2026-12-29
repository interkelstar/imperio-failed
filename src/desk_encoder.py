"""One private CPU GigaAM worker. Never share input-derived tensors across chunks."""
from contextlib import contextmanager


class _Geometry:
    """Supply the provider's optional geometry table on CPU for one chunk."""

    def __init__(self, encoder):
        self._block = encoder._forward_chunk
        self._layer = encoder._stream_layer
        self._active = None

    def block(self, x, encoded_len, state, lang_embedding=None):
        if (self._active is not None or x.is_cuda or tuple(x.shape) != (1, 4, 768)
                or type(state.position) is not int or state.position < 0 or state.position % 4
                or state.chunk_size != 4 or state.left_context != 32
                or state.valid is not None or lang_embedding is not None):
            raise RuntimeError('Unexpected streaming geometry')
        tables = {}
        self._active = state, tables
        try:
            return self._block(x, encoded_len, state, lang_embedding)
        finally:
            tables.clear()
            self._active = None

    def layer(self, layer, x, cache, state, ds, valid, geometry=None):
        if geometry is not None or self._active is None or self._active[0] is not state:
            raise RuntimeError('Unexpected streaming state')
        return self._layer(layer, x, cache, state, ds, valid, self._active[1])


@contextmanager
def configured(model):
    """Called after desktop quantization, once, before the startup warmup."""
    import modeling_gigaam as mg

    encoder = model.encoder
    stacks = encoder.encoder.encoders
    if (model.training or encoder.training or type(encoder) is not mg.ZapformerEncoder
            or encoder.language_film is not None or '_forward_chunk' in vars(encoder)
            or '_stream_layer' in vars(encoder) or tuple(encoder.downsampling_factor) != (1, 2, 1)
            or [len(s.layers) for s in stacks] != [4, 11, 4]
            or any(layer.self_attn.qdim != 32 for stack in stacks for layer in stack.layers)):
        raise RuntimeError('Unexpected desktop encoder')
    geometry = _Geometry(encoder)
    try:
        encoder._forward_chunk = geometry.block
        encoder._stream_layer = geometry.layer
        yield
    finally:
        # Break references to bound methods on both shutdown and startup
        # failure, before the interpreter begins to unload native modules.
        vars(encoder).pop('_stream_layer', None)
        vars(encoder).pop('_forward_chunk', None)
