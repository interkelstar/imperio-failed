"""Static middle-stack contract. Importing this module needs no ML libraries."""
from math import prod
from struct import Struct


INPUTS = dict(frame=(1, 4, 768), history=(11, 2, 16, 1024),
              cosine=(1, 1, 18, 16), sine=(1, 1, 18, 16), mask=(1, 1, 2, 18))
OUTPUTS = dict(encoded=(1, 4, 768), append=(11, 2, 2, 1024))
HEADER = Struct('<4sIII')
FRAME = 4 * prod(INPUTS['frame'])
MESSAGE = HEADER.size + FRAME


def key(position, valid):
    """Four 40 ms frames, aligned since reset. Position is in original frames."""
    assert position >= 0 and position % 4 == 0 and 1 <= valid <= 4
    return min(position, 32) // 2, (valid + 1) // 2


def geometry(past, size):
    """One block, so both new queries see all non-padding new keys.

    The second query cannot see the oldest history slot when the cache is full.
    Cached hidden states are unrotated. Reapply the source's local RoPE grid.
    """
    assert past in range(0, 17, 2) and size in (1, 2)
    positions = [max(0, j - 16 + past) for j in range(18)]
    bias = [[0. if max(16 - past, i) <= j < 16 + size else -10000.
             for j in range(18)] for i in range(2)]
    return positions, bias


def grids(encoder):
    import torch
    table, = encoder.encoder.rope_bank.tables.values()
    result = {}
    for past in range(0, 17, 2):
        for size in (1, 2):
            pos, bias = geometry(past, size)
            result[past, size] = (
                table.cos[:, :, pos, :].contiguous(), table.sin[:, :, pos, :].contiguous(),
                torch.tensor(bias, dtype=torch.float32).reshape(INPUTS['mask']))
    return result


def pack(generation, index, valid, data):
    assert len(data) == FRAME and generation > 0 and 1 <= valid <= 4
    return HEADER.pack(b'ZP01', generation, index, valid) + data


def unpack(message, generation, index, valid):
    assert len(message) == MESSAGE and 1 <= valid <= 4 and generation > 0
    assert HEADER.unpack_from(message) == (b'ZP01', generation, index, valid)
    return memoryview(message)[HEADER.size:]


def check():
    """Inert shape, mask and wire tests, including wrong generation and skipped index."""
    assert FRAME == 12288 and MESSAGE == 12304
    assert 4*prod(INPUTS['history']) == 1441792 and 4*prod(OUTPUTS['append']) == 180224
    for pos in range(0, 128, 4):
        for valid in range(1, 5):
            positions, bias = geometry(*key(pos, valid))
            for i, row in enumerate(bias):
                q = pos + 2*i
                wanted = [t for t in range(max(0, pos - 32), pos + valid, 2)
                          if t // 4 == q // 4 or q - 32 <= t <= q]
                actual = [pos - 32 + j*2 for j, v in enumerate(row) if v == 0.]
                assert wanted == actual and set(row) <= {-10000., 0.}
            used = min(pos, 32) // 2
            assert positions[16-used:] == list(range(used + 2))
    blob = bytes(range(256)) * 48
    message = pack(2, 9, 3, blob)
    assert unpack(message, 2, 9, 3) == blob
    for msg, g, n, v in [(message, 1, 9, 3), (message, 2, 8, 3), (message, 2, 9, 4),
                         (message[:-1], 2, 9, 3), (b'X'+message[1:], 2, 9, 3)]:
        try:
            unpack(msg, g, n, v)
        except AssertionError:
            continue
        raise AssertionError('A stale or invalid frame passed')


def fixed(encoder):
    """Build an eval-only FP32 module for a later static ONNX export.

    Input frame has already been zeroed past valid length as in _forward_chunk.
    Return only two new raw hidden states per layer and branch. No feedback
    in the graph and no persistent cache shared between streams.
    """
    import torch
    from modeling_gigaam import apply_rope

    class Middle(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.stack = encoder.encoder.encoders[1]
            assert len(self.stack.layers) == 11 and encoder.language_film is None
            assert all(p.dtype == torch.float32 and p.device.type == 'cpu'
                       for p in self.stack.parameters())
            for layer in self.stack.layers:
                a = layer.self_attn
                assert (a.heads, a.qdim, a.vdim) == (16, 32, 32)
                assert layer.conv_module is None and layer.feed_forward2 is None

        def forward(self, frame, history, cosine, sine, mask):
            s = self.stack
            start = frame.reshape(1, 2, 1536)
            x = s.proj(start)
            bypass = s.residual_scales[0] * x
            x = s.input_scale * x
            append = []
            for i, layer in enumerate(s.layers):
                a = layer.self_attn
                residual = x
                x = x + layer.feed_forward1(x)
                append.append(torch.cat((residual, x), dim=0))
                qk = torch.cat((history[i, :1], residual), dim=1)
                vg = torch.cat((history[i, 1:], x), dim=1)
                q, k = (apply_rope(z.reshape(1, 18, 16, 32).transpose(1, 2), cosine, sine)
                        for z in a.qk_in_proj(a.in_norm(qk)).chunk(2, dim=-1))
                v, gate_in, gate_out = a.vg_in_proj(vg).chunk(3, dim=-1)
                v = (v * gate_in.sigmoid()).reshape(1, 18, 16, 32).transpose(1, 2)
                scores = (q[:, :, 16:] * (32 ** -0.5)) @ k.transpose(-1, -2)
                attended = (torch.softmax(scores + mask, dim=-1) @ v).transpose(1, 2)
                x = x + a.out_proj(attended.reshape(1, 2, 512) * gate_out[:, 16:].sigmoid())
                x = layer.norm(residual + 0.25 * (x - residual))
                bypass = bypass + s.residual_scales[i + 1] * x
            result = start + s.proj(bypass, transpose=True)
            return result.reshape(1, 4, 768), torch.stack(append)

    return Middle().eval()


def validate_layout(encoder):
    """Compare native growing-history FP32 with fixed shapes on CPU only."""
    import torch
    from copy import deepcopy

    def native(frame, valid, state):
        s = encoder.encoder.encoders[1]
        start = frame.reshape(1, 2, 1536)
        x = s.proj(start)
        bypass = s.residual_scales[0] * x
        x = s.input_scale * x
        live = (torch.arange(4)[None] < valid)[:, ::2]
        for i, layer in enumerate(s.layers):
            x = encoder._stream_layer(layer, x, state.layers[4+i], state, 2, live)
            bypass = bypass + s.residual_scales[i+1] * x
        return (start + s.proj(bypass, transpose=True)).reshape(1, 4, 768)

    def compare(observed, expected):
        assert observed.dtype == expected.dtype == torch.float32
        assert torch.isfinite(observed).all() and torch.isfinite(expected).all()
        torch.testing.assert_close(observed, expected, atol=1e-3, rtol=1e-4)
        return float((observed - expected).abs().max())

    def shapes(values, schema):
        assert tuple(tuple(x.shape) for x in values) == tuple(schema.values())
        assert all(x.dtype == torch.float32 and x.is_contiguous() for x in values)

    with torch.inference_mode():
        graph, table = fixed(encoder), grids(encoder)
        generator = torch.Generator().manual_seed(4158)
        state = encoder.create_stream_state(4, 32)
        history = torch.zeros(INPUTS['history'])
        rows = []
        # Walk a stream across saturation. Fork each short terminal tail from
        # the same pre-chunk state. Never feed an invalid tail into a successor.
        for step in range(11):
            position = 4 * step
            assert state.position == position
            for valid in range(1, 5):
                case = state if valid == 4 else deepcopy(state)
                frame = torch.randn(INPUTS['frame'], generator=generator)
                frame[:, valid:] = 0
                reference = native(frame, valid, case)
                args = (frame, history, *table[key(position, valid)])
                shapes(args, INPUTS)
                result, delta = graph(*args)
                shapes((result, delta), OUTPUTS)
                updated = torch.cat((history[:, :, 2:], delta), dim=2)
                active = min(16, 2 * (step+1))
                expected = torch.stack([torch.cat((layer.query, layer.value), dim=0)
                                        for layer in case.layers[4:15]])
                rows.append(dict(position=position, valid=valid, output_max=compare(result, reference),
                                 state_max=compare(updated[:, :, -active:], expected)))
                if valid == 4:
                    history = updated
                    state.position += 4
        return rows
