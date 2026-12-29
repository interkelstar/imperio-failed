"""Offline CPU experiment on one pinned public synthetic dataset."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'.local/lab'
ASSETS = ROOT/'.local/span-qa'
DATA = HERE.parent/'page_reader_holdout/held.jsonl'
PIN = '308603e0ba4fc4167de63ea54943f19f0709ea1bd4aeafccf50a90368199db6a'
MANIFEST = 'd0df65d54e04dc3f33cc203e0ec0aa8a458a7e5513b2152b8f202c5b54f9043e'
sys.path.insert(0, str(HERE))
try:
    from evidence import assess, check, inputs, select
finally:
    sys.path.pop(0)


def emit(**event):
    print(json.dumps(event, allow_nan=False, separators=(',', ':')), flush=True)


def digest(path):
    check(path.resolve(strict=True) == path)
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def resources(live):
    manifest = HERE/'files.sha256'
    check(digest(manifest) == MANIFEST and digest(ASSETS/'files.sha256') == MANIFEST)
    for pair in manifest.read_text('ascii').splitlines():
        pin, name = pair.split('  ')
        path = ASSETS/name
        if not live and name == 'model.safetensors':
            check(path.resolve(strict=True) == path and path.stat().st_size == 1109846632)
        else:
            check(digest(path) == pin)
    config = json.loads((ASSETS/'config.json').read_bytes())
    check(config['model_type'] == 'xlm-roberta' and config['vocab_size'] == 250002)
    return config


def offline(name, args):
    if name in ('socket.connect', 'socket.bind', 'socket.sendto', 'socket.getaddrinfo',
                'socket.gethostbyname', 'subprocess.Popen', 'os.system'):
        raise OSError('Offline process')


def load(config):
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false', USE_TF='0',
                      HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      HF_HOME=str(ASSETS/'cache'), TRANSFORMERS_OFFLINE='1', TORCH_COMPILE_DISABLE='1')
    sys.path.insert(0, str(LAB))
    import torch
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    import sentencepiece
    import safetensors
    from safetensors.torch import load_file
    import transformers
    from transformers import XLMRobertaConfig, XLMRobertaForQuestionAnswering
    libraries = (torch, sentencepiece, safetensors, transformers)
    for lib in libraries:
        source = ROOT/'.local/aux' if lib is sentencepiece else LAB
        check(Path(lib.__file__).resolve().is_relative_to(source))
    emit(libraries={lib.__name__: lib.__version__ for lib in libraries}, device='cpu',
         threads=torch.get_num_threads(), interop=torch.get_num_interop_threads())

    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(ASSETS/'sentencepiece.bpe.model'))
    check(tokenizer.GetPieceSize() == 250000 and
          [tokenizer.IdToPiece(i) for i in range(3)] == ['<unk>', '<s>', '</s>'])
    cfg = XLMRobertaConfig(**{k: config[k] for k in (
        'attention_probs_dropout_prob', 'bos_token_id', 'eos_token_id', 'hidden_act',
        'hidden_dropout_prob', 'hidden_size', 'intermediate_size', 'layer_norm_eps',
        'max_position_embeddings', 'num_attention_heads', 'num_hidden_layers',
        'pad_token_id', 'type_vocab_size', 'vocab_size')})
    cfg._attn_implementation = 'eager'
    model = XLMRobertaForQuestionAnswering(cfg)
    state = load_file(str(ASSETS/'model.safetensors'), device='cpu')
    # Older exports include this constant. The installed library recreates it.
    positions = state.pop('roberta.embeddings.position_ids')
    check(torch.equal(positions, model.roberta.embeddings.position_ids))
    model.load_state_dict(state, strict=True)
    del state
    model.eval().requires_grad_(False)
    check(all(p.device.type == 'cpu' and p.dtype == torch.float32 for p in model.parameters()))

    def encode(text):
        codes = tokenizer.EncodeAsIds(text)
        check(codes and all(i == 0 or 3 <= i < 250000 for i in codes))
        return [i+1 if i else 3 for i in codes]

    @torch.inference_mode()
    def read(question, title, rows):
        ids, start, owners = inputs(encode, question, title, rows)
        meaningful = [i != 3 and bool(tokenizer.IdToPiece(i-1).replace('▁', '').strip())
                      for i in ids[start:-1]]
        x = torch.tensor([ids], dtype=torch.long, device='cpu')
        logits = model(input_ids=x, attention_mask=torch.ones_like(x), return_dict=True)
        vote = select(logits.start_logits[0].tolist(), logits.end_logits[0].tolist(),
                      start, owners, meaningful)
        return dict(tokens=len(ids), **vote)
    return read


@contextmanager
def exclusive():
    sys.path.insert(0, str(HERE.parent/'revision'))
    try:
        import startup_trace as guard
    finally:
        sys.path.pop(0)
    check(Path(guard.__file__).resolve() == HERE.parent/'revision/startup_trace.py')
    with guard.exclusive():
        check(guard.descendants_clear())
        host = guard.psutil.Process()
        start = guard.memory()
        check(start['available'] >= 6144 and start['headroom'] >= 5120)
        minimum = start.copy()
        peak = count = 0

        def sample():
            nonlocal count, peak
            mem = guard.memory()
            peak = max(peak, host.memory_info().private >> 20)
            for name in ('available', 'headroom'):
                minimum[name] = min(minimum[name], mem[name])
            check(mem['available'] >= 3072 and mem['headroom'] >= 2048)
            check(not host.net_connections('inet'))
            count += 1

        sample()
        yield sample
        sample()
        check(guard.descendants_clear())
        guard.check_idle()
        emit(samples=count, peak_private_mib=peak, minimum=minimum)


def score(prediction, gold):
    if prediction == gold:
        return 'hit' if gold else 'blocked'
    return 'wrong' if prediction else 'miss'


def times(values):
    ordered = sorted(values)
    if not ordered:
        return dict(n=0)
    return dict(n=len(ordered), median=round(median(ordered), 3),
                p90=ordered[ceil(.9*len(ordered))-1], maximum=ordered[-1])


def summarize(results):
    groups = ('fact', 'competitor', 'missing', 'report', 'other')
    summary = {}
    for stage in results[0]['predictions']:
        summary[stage] = {g: dict(Counter(score(r['predictions'][stage], r['answer'])
                                        for r in results if r['group'] == g)) for g in groups}
    final = summary['verified']
    screen = (final['fact'].get('hit', 0) >= 17 and final['competitor'].get('hit', 0) >= 8
              and not any(final[g].get('wrong', 0) for g in groups[:3]))
    return dict(stages=summary, evidence_screen=screen,
                first_ms=times([r['calls']['full']['wall_ms'] for r in results]),
                all_ms=times([r['ms'] for r in results]),
                selected_ms=times([r['ms'] for r in results if r['predictions']['verified']]),
                correct_ms=times([r['ms'] for r in results if r['answer'] and
                                  r['predictions']['verified'] == r['answer']]))


def main():
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
          and Path(sys.executable).resolve() == ROOT/'.local/py/python.exe'
          and all(p and Path(p).resolve().is_relative_to(ROOT) for p in sys.path))
    sys.addaudithook(offline)
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    check(digest(DATA) == PIN)
    rows = list(map(json.loads, DATA.read_bytes().splitlines()))
    check([r['id'] for r in rows] == list(range(1, 61)))
    emit(inputs=PIN, assets=MANIFEST, files={f.name:digest(f) for f in
         (Path(__file__), HERE/'evidence.py', HERE/'protocol.md')}, count=len(rows), live=args.run)
    if not args.run:
        resources(False)
        return
    start = clock()
    results = []
    with exclusive() as sample:
        config = resources(True)
        sample()
        reader = load(config)
        sample()
        emit(ready_ms=round(1000*(clock()-start), 3))
        for r in rows:
            outcome = assess(reader, r['speech'], r['title'], r['lines'])
            record = dict(id=r['id'], group=r['group'], answer=r['answer'], **outcome)
            emit(**record)
            results.append(record)
            sample()
    emit(complete=True, wall_ms=round(1000*(clock()-start), 3), **summarize(results))


if __name__ == '__main__':
    main()
