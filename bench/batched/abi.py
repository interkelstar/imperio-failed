"""Minimal Windows x64 binding pinned to ggml-org/llama.cpp b13368, never imported by the app."""
import ctypes as C
from hashlib import file_digest
import os
from pathlib import Path
import re
from struct import unpack_from


HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / '.local/desk-engine'
RUNTIME = ENGINE / 'runtime'
WEIGHTS = ENGINE / 'models/gemma-4-E4B_q4_0-it-00001-of-00004.gguf'
P, I, U, B, F, S, Z = C.c_void_p, C.c_int32, C.c_uint32, C.c_bool, C.c_float, C.c_char_p, C.c_size_t
LOG = C.CFUNCTYPE(None, I, S, P)


def fields(kind, names):
    return [(n, kind) for n in names.split()]


class Model(C.Structure):
    _fields_ = (fields(P, 'devices tensor_buft_overrides') +
                fields(I, 'n_gpu_layers split_mode load_mode lazy_mode main_gpu') +
                fields(P, 'tensor_split progress_callback progress_callback_user_data kv_overrides') +
                fields(B, 'vocab_only check_tensors use_extra_bufts no_host no_alloc load_mtp'))


class Context(C.Structure):
    _fields_ = (fields(U, 'n_ctx n_batch n_ubatch n_seq_max n_rs_seq n_outputs_max n_outputs_max_per_seq') +
                fields(I, 'n_threads n_threads_batch ctx_type rope_scaling_type pooling_type '
                          'attention_type flash_attn_type') +
                fields(F, 'rope_freq_base rope_freq_scale yarn_ext_factor yarn_attn_factor '
                          'yarn_beta_fast yarn_beta_slow') + fields(U, 'yarn_orig_ctx') +
                fields(P, 'cb_eval cb_eval_user_data') + fields(I, 'type_k type_v') +
                fields(Z, 'moe_cache_size') + fields(F, 'moe_cache_cpu_share') +
                fields(P, 'abort_callback abort_callback_data') +
                fields(B, 'embeddings offload_kqv no_perf op_offload swa_full kv_unified') +
                fields(P, 'samplers') + fields(Z, 'n_samplers') + fields(P, 'ctx_other'))


class Chain(C.Structure):
    _fields_ = [('no_perf', B)]


class Candidate(C.Structure):
    _fields_ = [('id', I), ('logit', F), ('p', F)]


class Candidates(C.Structure):
    _fields_ = [('data', C.POINTER(Candidate)), ('size', Z), ('selected', C.c_int64), ('sorted', B)]


# b13368 include/llama.h and ggml/include/ggml-backend.h, cdecl. Structures by value.
LLAMA = {
    'log_set': (None, LOG, P), 'backend_init': (None,), 'backend_free': (None,),
    'model_default_params': (Model,), 'model_load_from_file': (P, S, Model),
    'model_free': (None, P), 'model_get_vocab': (P, P), 'context_default_params': (Context,),
    'init_from_model': (P, P, Context), 'free': (None, P), 'get_memory': (P, P),
    'n_ctx_seq': (U, P), 'memory_seq_rm': (B, P, I, I, I), 'memory_clear': (None, P, B),
    'tokenize': (I, P, S, I, C.POINTER(I), I, B, B),
    'token_to_piece': (I, P, I, C.POINTER(C.c_char), I, I, B), 'vocab_is_eog': (B, P, I),
    'batch_ext_init': (P, P), 'batch_ext_free': (None, P), 'batch_ext_clear': (None, P),
    'batch_ext_add_token': (I, P, I, I), 'batch_ext_set_output_logits': (B, P, I, B),
    'batch_ext_set_pos': (B, P, I, C.POINTER(I)), 'process': (I, P, I, P),
    'synchronize': (None, P), 'get_logits_ith': (P, P, I),
    'sampler_chain_default_params': (Chain,), 'sampler_chain_init': (P, Chain),
    'sampler_chain_add': (None, P, P), 'sampler_init_grammar': (P, P, S, S),
    'sampler_init_greedy': (P,), 'sampler_sample': (I, P, P, I), 'sampler_free': (None, P),
    'sampler_apply': (None, P, C.POINTER(Candidates)), 'sampler_accept': (None, P, I),
}
GGML = {'load_all_from_path': (None, S), 'dev_by_name': (P, S)}
LIBS = {'llama.dll': ('llama_', LLAMA), 'ggml.dll': ('ggml_backend_', GGML),
        'ggml-base.dll': ('ggml_backend_', {'dev_description': (S, P)})}
BATCH = 1024
WINDOW = 4096


def require(good, what):
    if not good:
        raise RuntimeError(what)


def exports(data):
    """Read PE32+ export names as data. No mapping or LoadLibrary in the check."""
    def read(fmt, offset):
        return unpack_from('<' + fmt, data, offset)

    pe, = read('I', 60)
    sig, arch, count = read('4sHH', pe)
    size, = read('H', pe + 20)
    opt = pe + 24
    require(sig == b'PE\0\0' and arch == 0x8664 and read('H', opt) == (0x20b,), 'Expected AMD64 PE32+')
    sections = [read('IIII', opt + size + 40*i + 8) for i in range(count)]

    def offset(rva):
        return next(raw + rva - start for _, start, length, raw in sections
                    if start <= rva < start + length)

    directory = offset(*read('I', opt + 112))
    n, = read('I', directory + 24)
    names = offset(*read('I', directory + 32))
    result = set()
    for rva in read(f'{n}I', names):
        pos = offset(rva)
        result.add(data[pos:data.index(b'\0', pos)].decode('ascii'))
    return result


def verify(weights=False):
    require(os.name == 'nt' and C.sizeof(P) == 8, 'Native Windows x64 required')
    sizes = [C.sizeof(t) for t in (Model, Context, Chain, Candidate, Candidates)]
    offsets = [Model.tensor_split.offset, Model.vocab_only.offset, Context.cb_eval.offset,
               Context.swa_full.offset, Context.samplers.offset]
    require(sizes == [80, 176, 1, 12, 32] and offsets == [40, 72, 88, 148, 152] and
            Candidates.sorted.offset == 24, 'Wrong struct layout')
    pins = dict(s.split() for s in (HERE/'runtime.sha256').read_text('ascii').splitlines())
    require(set(p.name for p in RUNTIME.iterdir()) == set(pins), 'Unexpected runtime contents')
    for name, digest in pins.items():
        path = RUNTIME/name
        require(path.resolve() == RUNTIME/name, 'Unexpected runtime redirect')
        with path.open('rb') as f:
            require(file_digest(f, 'sha256').hexdigest() == digest, f'Unexpected bytes in {name}')
    for name, (prefix, table) in LIBS.items():
        missing = {prefix + k for k in table} - exports((RUNTIME/name).read_bytes())
        require(not missing, f'Exports missing from {name}: {sorted(missing)}')
    if weights:
        setup = (HERE.parent/'engine/Prepare-Engine.ps1').read_text('utf-8')
        model_pins = re.findall(r'Confirm-EngineFile "\$models\\\$base-(\d+-of-00004.gguf)" '
                                r"'([0-9a-f]{64})'", setup)
        require(len(model_pins) == 4, 'Unexpected GGUF inventory')
        for index, (suffix, digest) in enumerate(model_pins, 1):
            path = WEIGHTS.with_name(f'gemma-4-E4B_q4_0-it-{index:05}-of-00004.gguf')
            require(path.name.endswith(suffix) and path.resolve() == path, 'Wrong GGUF order or path')
            with path.open('rb') as f:
                require(file_digest(f, 'sha256').hexdigest() == digest, 'Wrong GGUF content')
    return dict(binary_count=len(pins), sizes=sizes, offsets=offsets,
                exports=sum(len(table) for _, table in LIBS.values()), weights=weights)
