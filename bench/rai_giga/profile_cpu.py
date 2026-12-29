"""Time the production INT8 region and separately exercise its static I/O."""
from hashlib import sha256
from math import ceil
from statistics import median
from time import perf_counter_ns as clock, process_time_ns
from unittest.mock import patch

import middle


def describe(data):
    """Input is nanoseconds. Retain the nearest-rank tails as well as a median."""
    data = sorted(data)
    if not data:
        return None
    ms = lambda ns: round(ns / 1e6, 5)
    return dict(n=len(data), median_ms=ms(median(data)), p95_ms=ms(data[ceil(.95*len(data))-1]),
                max_ms=ms(data[-1]), total_ms=ms(sum(data)))


def summary(rows):
    hot = [r for r in rows if 'middle_ns' in r]
    live = [r for r in hot if r['phase'] == 'live']
    assert hot and live
    groups = dict(active=live, filling=[r for r in live if r['position'] < 32],
                  full=[r for r in live if r['position'] >= 32],
                  other_live=[r for r in rows if r['phase'] == 'live' and 'middle_ns' not in r],
                  padding=[r for r in hot if r['phase'] == 'padding'],
                  finish=[r for r in rows if r['phase'] == 'finish'],
                  rescore=[r for r in rows if r['phase'] == 'rescore'])
    return {name:{k[:-3]:describe([r[k] for r in group if k in r])
                  for k in sorted({k for r in group for k in r if k.endswith('_ns')})}
            for name, group in groups.items()}


class Study:
    """One private synchronous worker. No reference or token crosses the pipe."""
    def __init__(self, model, prep):
        import numpy as np
        import torch
        self.np = np
        self.model = model
        self.encoder = encoder = model.encoder
        self.proj = encoder.encoder.encoders[1].proj
        self.prep = prep
        self.rows = []
        self.event = self.block = None
        assert encoder.frame_shift_ms == 40 and encoder.subsampling_factor == 4
        assert tuple(encoder.downsampling_factor) == (1, 2, 1)
        assert [len(s.layers) for s in encoder.encoder.encoders] == [4, 11, 4]
        assert encoder.language_film is None and torch.get_num_threads() == 2
        if prep:
            start = clock()
            with torch.inference_mode():
                self.table = {k:tuple(t.numpy() for t in values)
                              for k, values in middle.grids(encoder).items()}
            self.grid_ns = clock()-start

    def prepare(self, state, x):
        # A separate pass. Wire bytes never leave this process here.
        np = self.np
        r = self.event
        start = clock()
        if not state.position:
            self.cache = np.zeros(middle.INPUTS['history'], dtype=np.float32)
        wire = (r['case'], state.position//4, r['valid'])
        payload = middle.pack(*wire, x.detach().contiguous().numpy().tobytes())
        frame = np.frombuffer(middle.unpack(payload, *wire), dtype='<f4').reshape(middle.INPUTS['frame'])
        grid = self.table[middle.key(state.position, r['valid'])]
        args = dict(zip(middle.INPUTS, (frame, self.cache, *grid), strict=True))
        r['prepare_ns'] = clock() - start
        assert all(v.shape == middle.INPUTS[k] and v.flags.c_contiguous
                   and v.dtype == np.float32 for k, v in args.items())
        assert not frame[:, r['valid']:].any()

    def update(self, state, x, delta):
        np = self.np
        r = self.event
        layers = state.layers[4:15]
        current = np.stack([np.concatenate((l.query.detach().numpy(), l.value.detach().numpy()))
                            for l in layers])
        assert current.shape == (11, 2, min(16, state.position//2 + 2), 1024)
        add = np.ascontiguousarray(current[:, :, -2:])
        output = (x + delta).detach().reshape(1, 4, 768).contiguous().numpy()
        assert add.shape == middle.OUTPUTS['append'] and np.isfinite(current).all()
        assert output.shape == middle.OUTPUTS['encoded'] and np.isfinite(output).all()
        # The future graph returns the two slots above, so packing them from
        # a Torch reference and correctness comparisons are outside this cost.
        start = clock()
        self.cache = np.concatenate((self.cache[:, :, 2:], add), axis=2)
        wire = (r['case'], state.position//4, r['valid'])
        payload = middle.pack(*wire, output.tobytes())
        reply = np.frombuffer(middle.unpack(payload, *wire), dtype='<f4').reshape(output.shape).copy()
        r['update_ns'] = clock() - start
        assert np.array_equal(reply, output)
        assert self.cache.flags.c_contiguous and np.array_equal(self.cache[:, :, -current.shape[2]:], current)
        assert not self.cache[:, :, :16-current.shape[2]].any()

    def monitor(self, bank, order):
        # The stack's forward() is bypassed by streaming. Its shared
        # OrthogonalLinear is called once normally and once transposed.
        chunk = self.encoder._forward_chunk
        project = self.proj.forward

        def watch_chunk(x, lengths, state, lang_embedding=None):
            assert self.event is not None and self.event['phase'] != 'rescore'
            assert self.block is None and 'chunk_ns' not in self.event
            assert tuple(x.shape) == (1, 4, 768) and lang_embedding is None
            assert state.chunk_size == 4 and state.left_context == 32
            self.event.update(position=state.position, valid=int(lengths[0]))
            middle.key(state.position, self.event['valid'])
            self.block = state
            self.forward = None
            start = clock()
            out = chunk(x, lengths, state, lang_embedding)
            self.event['chunk_ns'] = clock()-start
            assert 'middle_ns' in self.event and self.forward is None
            self.block = None
            return out

        def watch_projection(x, transpose=False):
            if self.block is None:
                # The bidirectional rescore uses the same module. It cannot
                # reuse the streaming cache and is not part of this region.
                assert self.event['phase'] == 'rescore'
                return project(x, transpose=transpose)
            if not transpose:
                assert self.forward is None and 'middle_ns' not in self.event
                assert tuple(x.shape) == (1, 2, 1536)
                if self.prep:
                    self.prepare(self.block, x)
                self.forward = x
                self.started = clock()
                return project(x)
            delta = project(x, transpose=True)
            elapsed = clock() - self.started
            assert self.forward is not None and tuple(x.shape) == (1, 2, 1024)
            self.event['middle_ns'] = elapsed
            if self.prep:
                self.update(self.block, self.forward, delta)
            self.forward = None
            return delta

        with patch.object(self.encoder, '_forward_chunk', watch_chunk), \
                patch.object(self.proj, 'forward', watch_projection):
            start, cpu = clock(), process_time_ns()
            result = {k:self.clip(bank[k], i) for i, k in enumerate(order, 1)}
            wall, process = clock()-start, process_time_ns()-cpu
        assert len(result) == len(bank) and self.event is self.block is None
        report = dict(wall_ns=wall, process_ns=process, samples=self.rows, summary=summary(self.rows))
        if self.prep:
            report.update(grid_ns=self.grid_ns)
        return result, report

    def clip(self, pcm, number):
        import next_giga as g
        assert 0 < len(pcm) <= g.FINAL_CONTEXT_BYTES and len(pcm)%1280 == 0
        assert g.RIGHT_CONTEXT_PACKETS == 4
        decoder = g.DesktopDecoder(self.model)
        assert decoder.stream.future_context_ms == 160
        timings, records = [], []
        first = len(self.rows)

        def timed(phase, fn):
            self.event = dict(phase=phase, case=number)
            start = clock()
            result = fn()
            self.event['call_ns'] = duration = clock()-start
            if 'middle_ns' in self.event:
                assert 0 < self.event['middle_ns'] <= self.event['chunk_ns'] <= duration
            self.rows.append(self.event)
            self.event = None
            return result, duration

        for phase, part in [('live', pcm), ('padding', bytes(1280 * g.RIGHT_CONTEXT_PACKETS))]:
            for offset in range(0, len(part), 1280):
                packet = part[offset:offset+1280]
                text, duration = timed(phase, lambda: decoder.feed(packet))
                records.append([sha256(text.encode()).hexdigest(), *decoder.markers()])
                timings.append(round(duration/1e6, 4))
        final, flush = timed('finish', decoder.finish)
        markers = decoder.markers(final=True)
        refined, rescore = timed('rescore', decoder.rescore)
        events = self.rows[first:]
        # n packets of 640 samples yield 4n-1 mel frames before the flush.
        assert all(('middle_ns' in r) == (i >= 5 and i%4 == 1) and r.get('valid', 4) == 4
                   for i, r in enumerate(events[:-2], 1))
        assert events[-2]['valid'] == (len(records)-1)%4 + 1 and 'middle_ns' not in events[-1]
        positions = [r['position'] for r in events if 'middle_ns' in r]
        assert positions == list(range(0, len(records), 4))
        return dict(packets=records, final=[sha256(final.encode()).hexdigest(), *markers],
                    rescore=sha256(refined.encode()).hexdigest(), feed_ms=timings,
                    finish_ms=round((flush+rescore)/1e6, 4))


def profile(model, bank, stock):
    evidence, runs = [], {}
    for mode, keys in [('timing', list(bank)), ('preparation', list(reversed(bank)))]:
        probe = Study(model, mode == 'preparation')
        records, runs[mode] = probe.monitor(bank, keys)
        evidence.append(records)
    return dict(mode='current', rows=evidence, state=stock.fingerprint(model), measurements=runs)
