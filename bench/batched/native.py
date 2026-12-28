"""The isolated benchmark child's sole llama.cpp context. One caller, no UI, no dispatch."""
from contextlib import contextmanager, ExitStack
from math import isfinite
from types import SimpleNamespace
import re

from abi import BATCH, WINDOW, C, I, P, LIBS, LOG, RUNTIME, WEIGHTS, Candidate, Candidates, require, os


def checked(value, field):
    require(value, 'Unavailable: '+field)
    return value


class Native:
    def __init__(self, stack, singleton):
        self.singleton = singleton
        self.accepted = self.fallback = 0
        stack.enter_context(os.add_dll_directory(str(RUNTIME)))
        lib = SimpleNamespace()
        self.api = lib
        for name, (prefix, table) in LIBS.items():
            dll = C.CDLL(str(RUNTIME/name), winmode=0x100 | 0x400 | 0x800)
            for key, (restype, *args) in table.items():
                func = getattr(dll, prefix + key)
                func.restype, func.argtypes = restype, args
                setattr(lib, key, func)

        self.placement = {}

        @LOG
        def log(level, message, data):
            # No free-form model logs, history, file paths or speech leave this callback.
            if m := re.search(rb'offloaded\s+(\d+)/(\d+)\s+layers', message):
                self.placement['layers'] = list(map(int, m.groups()))
            if m := re.search(rb'Vulkan0\s+model buffer size\s*=\s*([\d.]+)\s*MiB', message):
                self.placement['vulkan_model_mib'] = float(m[1])

        self.callback = log
        lib.log_set(log, None)
        stack.callback(lib.log_set, LOG(), None)
        lib.load_all_from_path(os.fsencode(RUNTIME))
        lib.backend_init()
        stack.callback(lib.backend_free)
        gpu = checked(lib.dev_by_name(b'Vulkan0'), 'Vulkan0')
        device = checked(lib.dev_description(gpu), 'GPU description').decode('utf-8')
        require('AMD' in device or 'Radeon' in device, 'Expected AMD GPU, no CPU fallback')
        self.placement.update(adapter=device)
        self.devices = (P*2)(gpu, None)
        mp = lib.model_default_params()
        mp.devices = C.cast(self.devices, P)
        mp.n_gpu_layers = -1
        model = checked(lib.model_load_from_file(os.fsencode(WEIGHTS), mp), 'E4B')
        stack.callback(lib.model_free, model)
        self.vocab = checked(lib.model_get_vocab(model), 'vocabulary')
        cp = lib.context_default_params()
        cp.n_seq_max, cp.n_ctx = 5, 5*WINDOW
        cp.n_threads = cp.n_threads_batch = 4
        cp.n_batch = cp.n_ubatch = BATCH
        cp.kv_unified = cp.swa_full = True
        self.ctx = checked(lib.init_from_model(model, cp), 'context')
        stack.callback(lib.free, self.ctx)
        self.placement.update(context_per_slot=lib.n_ctx_seq(self.ctx), sequences=cp.n_seq_max)
        require(lib.n_ctx_seq(self.ctx) >= WINDOW, 'Insufficient context per sequence')
        self.memory = checked(lib.get_memory(self.ctx), 'memory')
        self.batch = checked(lib.batch_ext_init(self.ctx), 'batch')
        stack.callback(lib.batch_ext_free, self.batch)

    def tokens(self, text, *, special=True):
        raw = text.encode('utf-8')
        output = (I*WINDOW)()
        n = self.api.tokenize(self.vocab, raw, len(raw), output, WINDOW, special, special)
        require(0 < n <= WINDOW, 'Tokenization overflow')
        return output[:n]

    def piece(self, token):
        if self.api.vocab_is_eog(self.vocab, token):
            return None
        buf = C.create_string_buffer(1024)
        n = self.api.token_to_piece(self.vocab, token, buf, len(buf), 0, False)
        require(0 < n <= len(buf), 'Invalid token piece')
        return buf.raw[:n]

    def configure_bias(self, weight, expected_id):
        # Cross-check the server's one-token bias against this vocabulary.
        token, = self.tokens('A', special=False)
        require(token == expected_id and token >= 0 and self.piece(token) == b'A'
                and isfinite(weight) and 0 < weight < 100, 'Unsupported attribution token')
        self.bias = token, C.c_float(weight).value

    def attributed(self, index, winner):
        """One terminal A/B answer. No logit modification or second sample.

        For a single positive bias, only the winner of the complete unmodified
        grammar or the boosted legal token can win. The grammar is discarded
        immediately. This shortcut would be invalid for a continued stream.
        """
        token, weight = self.bias
        value = self.piece(winner)
        require(value in (b'A', b'B'), 'Unexpected attribution answer')
        if value == b'A':
            return winner
        # Both IDs come from this same pinned model. No input-supplied offsets.
        logits = C.cast(checked(self.api.get_logits_ith(self.ctx, index), 'attribution logits'),
                        C.POINTER(C.c_float))
        boosted, best = C.c_float(logits[token]+weight).value, logits[winner]
        require(isfinite(boosted) and isfinite(best) and boosted != best,
                'Ambiguous attribution result')
        return token if boosted > best else winner

    @contextmanager
    def sampler(self, grammar):
        lib = self.api
        chain = checked(lib.sampler_chain_init(lib.sampler_chain_default_params()), 'chain')
        gate = greedy = None
        try:
            if grammar:
                gate = lib.sampler_init_grammar(self.vocab, grammar.encode(), b'root')
                lib.sampler_chain_add(chain, checked(gate, 'grammar'))
            lib.sampler_chain_add(chain, checked(lib.sampler_init_greedy(), 'greedy'))
            if self.singleton and gate:
                # This stateless argmax never advances the grammar by itself.
                greedy = checked(lib.sampler_init_greedy(), 'unconstrained greedy')
            yield chain, gate, greedy
        finally:
            if greedy:
                lib.sampler_free(greedy)
            lib.sampler_free(chain)

    def clear(self):
        self.api.memory_clear(self.memory, True)

    def trim(self, seq, keep):
        require(self.api.memory_seq_rm(self.memory, seq, keep, -1), 'Cannot truncate sequence')

    def process(self, entries):
        require(0 < len(entries) <= BATCH, 'Batch overflow')
        lib = self.api
        lib.batch_ext_clear(self.batch)
        for expected, (seq, pos, token, output) in enumerate(entries):
            index = lib.batch_ext_add_token(self.batch, seq, token)
            require(index == expected, f'Invalid batch index {index}')
            require(lib.batch_ext_set_pos(self.batch, index, C.byref(I(pos))), 'Invalid position')
            require(lib.batch_ext_set_output_logits(self.batch, index, output), 'Invalid logits request')
        status = lib.process(self.ctx, 1, self.batch)  # LLAMA_PROCESS_TYPE_DECODE
        require(status == 0, f'llama_process error {status}')
        lib.synchronize(self.ctx)

    def sample(self, sampler, index):
        require(self.api.get_logits_ith(self.ctx, index), 'Unmapped logits')
        chain, gate, greedy = sampler
        if greedy:
            # b13368 common/sampling.cpp: check the best ID in isolation.
            # The incoming logits and the grammar state both remain untouched
            # on rejection, so fallback still sees the entire vocabulary.
            token = self.api.sampler_sample(greedy, self.ctx, index)
            require(token >= 0, 'Invalid proposal')
            item = Candidate(token, 1., 0.)
            single = Candidates(C.pointer(item), 1, -1, False)
            self.api.sampler_apply(gate, C.byref(single))
            require(single.size == 1 and single.data[0].id == token, 'Invalid grammar response')
            if single.data[0].logit == 1.:
                self.api.sampler_accept(chain, token)
                self.accepted += 1
                return token
            self.fallback += 1
        token = self.api.sampler_sample(chain, self.ctx, index)  # Also accepts it into this grammar.
        require(token >= 0, 'Invalid sampled token')
        return token


@contextmanager
def open_native(singleton=False):
    with ExitStack() as stack:
        yield Native(stack, singleton)
