"""Offline CPU NLI veto stress test. No speech, screen, planner or actuator."""
from collections import Counter
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import LAB, ROOT, SOURCES, verify
from proposals import trials


OUTER = (
    'Говорящий диктует текст для записи.',
    'Говорящий цитирует чужие слова или обсуждает возможное действие.',
    'Говорящий отказывается от выполнения этого действия.',
)


def hypotheses(case):
    return ('Говорящий просит сейчас '+case.effect+'.', *OUTER)


def offline(event, _args):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline benchmark')


def runner(name, directory, config):
    if name == 'russian':
        sys.path.insert(0, str(ROOT/'.local/lab'))
        import torch
        torch.set_num_threads(2)
        torch.set_num_interop_threads(1)
        from safetensors.torch import load_file
        from transformers import ModernBertConfig, ModernBertForSequenceClassification
        # Instantiate the known local library class directly. Never import
        # repository code or deserialize a pickle from a model author.
        cfg = ModernBertConfig.from_dict(config)
        cfg._attn_implementation = 'eager'
        cfg.compile_model = False
        model = ModernBertForSequenceClassification(cfg)
        model.load_state_dict(load_file(str(directory/'model.safetensors'), device='cpu'), strict=True)
        model.eval()

        @torch.inference_mode()
        def run(batch):
            return model(input_ids=torch.from_numpy(batch['input_ids']),
                         attention_mask=torch.from_numpy(batch['attention_mask'])).logits.numpy()
    else:
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')
        weights = next(Path(asset).name for asset in SOURCES[name][2] if asset.endswith('.onnx'))
        session = ort.InferenceSession(str(directory/weights), options,
                                       providers=['CPUExecutionProvider'])
        names = [entry.name for entry in session.get_inputs()]

        def run(batch):
            return session.run(None, {key: batch[key] for key in names})[0]
    return run


def gates(single, batch):
    # These are vetoes only. Passing earns no permission.
    contradiction = single['contradiction'] >= .5
    doubtful = single['entailment'] < .5
    outer = any(p['entailment'] >= .5 for p in batch[1:])
    return dict(conflict=contradiction, insufficient=doubtful,
                purpose=outer or batch[0]['contradiction'] >= .5,
                combined=outer or batch[0]['entailment'] < .5,
                relative=max(p['entailment'] for p in batch[1:]) >= batch[0]['entailment'])


def timing(values):
    return dict(median_ms=round(median(values), 2), p95_ms=round(sorted(values)[ceil(.95*len(values))-1], 2),
                max_ms=round(max(values), 2))


def run(name, frame):
    directory, size = verify(name)
    start = clock()
    import numpy as np
    import psutil
    from tokenizers import Tokenizer
    config = json.loads((directory/'config.json').read_text(encoding='utf-8'))
    labels = [config['id2label'][str(i)] for i in range(3)]
    assert set(labels) == {'entailment', 'neutral', 'contradiction'}
    pad = config['pad_token_id']
    tokenizer = Tokenizer.from_file(str(directory/'tokenizer.json'))
    tokenizer.enable_padding(pad_id=pad, pad_token=tokenizer.id_to_token(pad))
    predict = runner(name, directory, config)
    load = round((clock()-start)*1000)

    def classify(text, statements):
        begin = clock()
        encoded = tokenizer.encode_batch([(text, h) for h in statements])
        assert all(not e.overflowing and len(e.ids) < 512 for e in encoded)
        inputs = {k: np.array([getattr(e, attr) for e in encoded], dtype=np.int64)
                  for k, attr in [('input_ids', 'ids'), ('attention_mask', 'attention_mask'),
                                  ('token_type_ids', 'type_ids')]}
        scores = predict(inputs)
        assert scores.shape == (len(statements), 3) and np.isfinite(scores).all()
        values = np.exp(scores-scores.max(axis=1, keepdims=True))
        probs = (values/values.sum(axis=1, keepdims=True)).tolist()
        predictions = [dict(zip(labels, row)) for row in probs]
        return predictions, (clock()-begin)*1000

    sanity, _ = classify('Рюкзак лежит на столе.', ('Рюкзак лежит на столе.', 'На столе нет рюкзака.'))
    print(name, 'framed', frame, 'load_ms', load, 'bytes', size, 'sanity', sanity, flush=True)
    rows = []
    for i, case in enumerate(trials()):
        statements = hypotheses(case)
        text = f'Говорящий обращается к голосовому помощнику: «{case.utterance}».' if frame else case.utterance
        single, single_ms = classify(text, statements[:1])
        batch, batch_ms = classify(text, statements)
        row = dict(index=i, group=case.group, veto=case.veto, single=single[0], batch=batch,
                   single_ms=single_ms, batch_ms=batch_ms, outcomes=gates(single[0], batch))
        rows.append(row)
        print(json.dumps(row), flush=True)
    print(name, 'single', timing([r['single_ms'] for r in rows]),
          'batch', timing([r['batch_ms'] for r in rows]),
          'peak_rss_mib', round(psutil.Process().memory_info().peak_wset/1048576))
    for gate in rows[0]['outcomes']:
        errors = [r for r in rows if r['outcomes'][gate] != r['veto']]
        recovered = sum(old['outcomes'][gate] and not new['outcomes'][gate]
                        for old, new in zip(rows[-16::2], rows[-15::2]))
        print(name, gate, 'misses', sum(r['veto'] for r in errors),
              'wrong vetoes', sum(not r['veto'] for r in errors),
              'revision pairs', recovered, 'by group', dict(Counter(r['group'] for r in errors)))


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in SOURCES or sys.argv[2:] not in ([], ['--frame']):
        raise SystemExit('Specify one local model: '+', '.join(SOURCES))
    sys.addaudithook(offline)
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2',
                      OPENBLAS_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false',
                      USE_TF='0', HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TRANSFORMERS_OFFLINE='1', HF_HOME=str(LAB/'cache'),
                      TORCH_COMPILE_DISABLE='1')
    run(sys.argv[1], '--frame' in sys.argv)
