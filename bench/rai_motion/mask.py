"""Prepare fixed-width FP32 attention and numeric Course fixtures. CPU only."""
import argparse
import base64
from collections import Counter
import ctypes as ct
import gc
import json
from math import prod
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import probe  # Reuse the socket audit hook and supervised single-child job.
from probe import check, sha


LAB = HERE.parents[1] / '.local'
PY = LAB / 'py/python.exe'
WHEELS = LAB / 'actors-graph'
DATA = LAB / 'frames-1798513502501590900'
GRAPH = DATA / 'fp32.onnx'
BLOB = DATA / 'fp32.bin'
REPORT = DATA / 'report.json'
TOKENIZER = LAB / 'nli-lab/russian/tokenizer.json'
CONFIG = TOKENIZER.with_name('config.json')
JOURNAL = LAB / 'course-1798513841862193800.jsonl'
LENGTH, LAYERS, PAD, VOCAB = 32, 22, 50283, 50368
KEY = 'attention_mask'
HEADS = ('p', 'a', 't')
TOL = 1e-3
PINS = {
    PY: '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a',
    PY.with_name('python312._pth'): '89cdb09753fc0f7ee3ae73f03090a1c201dc42e5495df2b748515b76e23c2ec3',
    REPORT: '20d44fc87b1eda9eb801e34e814fe0be3397c670b3411a45440c5e6305cd8aa3',
    GRAPH: 'bd976961d419ef55f7d11fd782f0c4946ab5e51198b11498578bbdde3acee3ff',
    BLOB: 'b96264d45057d96b2d6f99c58fd02832c9e6edf5df8fbd8d7e999c1079e130cb',
    TOKENIZER: '996fa12f26e0e0874f8af6eee635885db2ee83caa7267e8c9853ac70e6af2b9c',
    CONFIG: '54762f8abcbc98ee77e4103c569bed860aaa3125f853ec7c16c26f9776f98421',
    JOURNAL: '37d57d4ca92193b868322704c18b8496852dacef901156ef47ca4853d20a8f88',
}
# Native entry points from the development wheels' RECORD files.
BINARIES = {
    'actors-graph/onnx/onnx_cpp2py_export.pyd': 'lBgF--VmNfEm7njrUyjNjTqCrcJOiCYjuvxS8CTQDUU',
    'actors-graph/ml_dtypes/_ml_dtypes_ext.cp312-win_amd64.pyd': 'SUhJXyRnjDW4jtt9SEVyzXrGON1zshQHdvUBtvFI34E',
    'py/onnxruntime/capi/onnxruntime.dll': 'RDwAZfzboXYY3e8FBQMI9LRxiTxcfaAzfWlXyQc62Kc',
    'py/onnxruntime/capi/onnxruntime_pybind11_state.pyd': '1NnfdkBk3ukhbfqaOTO-rvxIC5xCGmLT9oEWjOyQwjw',
    'py/numpy/_core/_multiarray_umath.cp312-win_amd64.pyd': 'UP7icG3ii5vB0Q-L29GYZo9aDd-ogwpAdOdjjbj8zNI',
    'py/google/_upb/_message.pyd': '4MlzfTU6z_Vj3wEZ2jNtI-tOYh5-z_8SU-XCkvE65qo',
    'aux/tokenizers/tokenizers.pyd': 'esuD9biRNll-DRS3iNgpF78ocN-UV1v3fhJzHE5JxN8',
    'aux/psutil/_psutil_windows.pyd': 'ADVFCAG9fZOOnhRsXsKOYZy1pfShjNxTrH6XNMf5T3g',
}


def validate(full):
    check(sys.flags.isolated and sys.dont_write_bytecode and Path(sys.executable) == PY
          and Path(probe.__file__).resolve() == HERE/'probe.py' and probe.LAB == LAB
          and probe.JOB_GIB == 6 and probe.RESERVE_GIB >= 2, 'Expected private development runtime')
    for path, digest in PINS.items():
        if full or path in (PY, PY.with_name('python312._pth'), REPORT, CONFIG):
            check(sha(path).hex() == digest, f'Changed {path.name}')
        else:
            check(path.resolve(strict=True) == path and path.is_file(), 'Invalid source')
    for name, digest in BINARIES.items():
        path = LAB / name
        check(path.resolve(strict=True) == path and path.is_file(), 'Missing native component')
        if full or name.startswith('aux/psutil/'):
            check(base64.urlsafe_b64encode(sha(path)).decode().rstrip('=') == digest, f'Changed {name}')
    report = json.loads(REPORT.read_bytes())
    check(report['opset'] == 17 and report['heads'] == list(HEADS), 'Unexpected export format')
    files = report['fp32']['files']
    check(files.keys() == {GRAPH.name, BLOB.name}, 'Unexpected graph files')
    for path in (GRAPH, BLOB):
        check(files[path.name] == dict(bytes=path.stat().st_size, sha256=PINS[path]), 'Export mismatch')
    cfg = json.loads(CONFIG.read_bytes())
    check((cfg['num_hidden_layers'], cfg['pad_token_id'], cfg['vocab_size']) == (LAYERS, PAD, VOCAB),
          'Unexpected encoder configuration')


def convert(onnx, output):
    model = onnx.load_model(str(GRAPH), load_external_data=False)
    graph, tp = model.graph, onnx.TensorProto
    check(model.ir_version == 9 and [(p.domain, p.version) for p in model.opset_import] == [('', 17)]
          and graph.name == 'ActorRoles' and [i.name for i in graph.input] == ['input_ids']
          and [o.name for o in graph.output] == list(HEADS), 'Unexpected graph')
    end = count = 0
    for tensor in graph.initializer:
        if tensor.data_location == tp.EXTERNAL:
            data = {field.key: field.value for field in tensor.external_data}
            size, start = int(data['length']), int(data['offset'])
            check(len(tensor.external_data) == len(data) == 3 and data['location'] == BLOB.name
                  and tensor.data_type == tp.FLOAT and not tensor.raw_data and size == 4 * prod(tensor.dims)
                  and size > 0 and start == (end + 4095) // 4096 * 4096, 'Unexpected external tensor')
            end, count = start + size, count + 1
    check(count == 1 + 4 * LAYERS and end == BLOB.stat().st_size, 'Unexpected external layout')
    for info in (graph.input[0], graph.output[0]):
        dim = info.type.tensor_type.shape.dim[1]
        check(dim.dim_param == 'tokens', 'Expected dynamic token axis')
        dim.dim_value = LENGTH
    graph.input.append(onnx.helper.make_tensor_value_info(KEY, tp.FLOAT, [1, 1, 1, LENGTH]))
    nodes = []
    producers = {output: node for node in graph.node for output in node.output}
    layers = 0
    for node in graph.node:
        if node.op_type == 'Softmax':
            scores, = node.input
            attrs = {a.name: onnx.helper.get_attribute_value(a) for a in node.attribute}
            check(attrs == {'axis': -1} and producers[scores].op_type in ('Mul', 'Add')
                  and len(node.output) == 1
                  and [n.op_type for n in graph.node if node.output[0] in n.input] == ['MatMul'],
                  'Unexpected attention topology')
            # Retain scaling and any original local window mask.
            name = f'padding_keys_{layers}'
            nodes.append(onnx.helper.make_node('Add', [scores, KEY], [name], name=name))
            node.input[0] = name
            layers += 1
        nodes.append(node)
    check(layers == LAYERS, 'Incomplete attention coverage')
    del graph.node[:]
    graph.node.extend(nodes)
    with output.open('xb') as f:
        f.write(model.SerializeToString(deterministic=True))


def examples(np, tok):
    """Keep the original order and first occurrence per token vector, without reading labels."""
    rows = [(0, list(range(1000, 1000+n)), [-1]*n) for n in range(1, LENGTH+1)]
    seen, lengths = set(), Counter()
    skipped = 0
    data = JOURNAL.read_bytes().splitlines()
    check(len(data) == 80, 'Unexpected Course journal')
    for line in data:
        trial = json.loads(line)
        check(trial['identity'] == f'{DATA.name}/int8/{PINS[REPORT]}', 'Different Course graph')
        for item in trial['proposals']:
            text = item['words']
            if not text:
                continue
            encoded = tok.encode(text)
            ids = encoded.ids
            n = len(ids)
            check(not encoded.overflowing and n > 0 and PAD not in ids
                  and all(0 <= i < VOCAB for i in ids), 'Invalid tokenization')
            if n > LENGTH:
                skipped += 1
                continue
            if tuple(ids) in seen:
                continue
            seen.add(tuple(ids))
            lengths[n] += 1
            if len(seen) > 64 and lengths[n] > 1:
                continue
            words = []
            for lo, hi in encoded.offsets:
                while lo < hi and text[lo].isspace():
                    lo += 1
                words.append(text[:lo].count(' ') if lo < hi else -1)
            check(len(words) == n and set(words) == set(range(-1, len(text.split()))), 'Bad word offsets')
            rows.append((1, ids, words))
    check(len(seen) >= 64 and {len(ids) for kind, ids, _ in rows if kind} == set(lengths),
          'Incomplete Course coverage')
    shape = (len(rows), LENGTH)
    inputs = dict(input_ids=np.full(shape, PAD, np.int64),
                  attention_mask=np.full((len(rows), 1, 1, LENGTH), -10000., np.float32),
                  lengths=np.empty(len(rows), np.int64), kind=np.empty(len(rows), np.int64),
                  word_ids=np.full(shape, -1, np.int64))
    for i, (kind, ids, words) in enumerate(rows):
        n = len(ids)
        inputs['input_ids'][i, :n] = ids
        inputs[KEY][i, :, :, :n] = 0.
        inputs['lengths'][i], inputs['kind'][i] = n, kind
        inputs['word_ids'][i, :n] = words
    return inputs, dict(unique_by_length=dict(sorted(lengths.items())), over_limit=skipped,
                        selected=len(rows)-LENGTH)


def session(ort, path, fixed):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.enable_cpu_mem_arena = False
    opts.add_session_config_entry('session.intra_op.allow_spinning', '0')
    runtime = ort.InferenceSession(str(path), sess_options=opts, providers=[probe.CPU], enable_fallback=0)
    runtime.disable_fallback()
    n = LENGTH if fixed else 'tokens'
    inputs = [('input_ids', 'tensor(int64)', [1, n])]
    if fixed:
        inputs.append((KEY, 'tensor(float)', [1, 1, 1, n]))
    outputs = [('p', 'tensor(float)', [1, n, 5]), ('a', 'tensor(float)', [1, 3]),
               ('t', 'tensor(float)', [1, 5])]
    check(runtime.get_providers() == [probe.CPU]
          and [(x.name, x.type, x.shape) for x in runtime.get_inputs()] == inputs
          and [(x.name, x.type, x.shape) for x in runtime.get_outputs()] == outputs, 'Bad CPU contract')
    return runtime


def infer(np, runtime, ids, mask=None):
    feed = {'input_ids': ids}
    if mask is not None:
        feed[KEY] = mask
    result = runtime.run(list(HEADS), feed)
    for x, shape in zip(result, [(1, ids.shape[1], 5), (1, 3), (1, 5)], strict=True):
        check(x.shape == shape and x.dtype == np.float32 and np.isfinite(x).all(), 'Bad logits')
    return result


def reference(np, runtime, cases):
    count = len(cases['lengths'])
    cases.update(p=np.zeros((count, LENGTH, 5), np.float32), a=np.empty((count, 3), np.float32),
                 t=np.empty((count, 5), np.float32))
    for i, n in enumerate(cases['lengths']):
        values = infer(np, runtime, cases['input_ids'][i:i+1, :n])
        cases['p'][i, :n], cases['a'][i], cases['t'][i] = (x[0] for x in values)


def compare(np, runtime, cases):
    summary = {}
    for i, n in enumerate(cases['lengths']):
        ids = cases['input_ids'][i:i+1]
        mask = cases[KEY][i:i+1]
        labels = cases['word_ids'][i, :n]
        baseline = (cases['p'][i, :n], cases['a'][i], cases['t'][i])
        variant = ids.copy()
        variant[:, n:] = np.arange(12000+n, 12000+LENGTH)
        for name, feed in [('padded', ids), ('replaced_tail', variant)]:
            if n == LENGTH and name == 'replaced_tail':
                continue
            p, a, t = infer(np, runtime, feed, mask)
            group = name + ('_course' if cases['kind'][i] else '_numeric')
            result = summary.setdefault(group, {k: dict(max_abs=0., changed=0, total=0)
                                                for k in (*HEADS, 'words')})
            def measure(head, x, y):
                row = result[head]
                row['max_abs'] = max(row['max_abs'], float(np.max(np.abs(x.astype(np.float64)-y))))
                row['changed'] += int(np.count_nonzero(x.argmax(-1) != y.argmax(-1)))
                row['total'] += int(np.prod(x.shape[:-1]))
            for key, x, y in zip(HEADS, baseline, [p[0, :n], a[0], t[0]], strict=True):
                measure(key, x, y)
            for word in range(int(labels.max()) + 1):
                measure('words', baseline[0][labels == word].mean(0), p[0, :n][labels == word].mean(0))
    # This counterfactual is confined to the numeric control. Do not retain it as a valid feed.
    p, _, _ = infer(np, runtime, cases['input_ids'][6:7], np.zeros_like(cases[KEY][6:7]))
    unmasked = float(np.max(np.abs(p[0, :7] - cases['p'][6, :7])))
    passed = unmasked > TOL and all(not row['changed'] and row['max_abs'] <= TOL
                                    for group in summary.values() for row in group.values())
    return dict(pass_cpu=passed, unmasked_control=unmasked, groups=summary)


def write(path, info):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(info, f, allow_nan=False, indent=2)
        f.write('\n')


def prepare(work):
    validate(True)
    sys.path.append(str(WHEELS))
    import numpy as np
    import onnx
    import onnxruntime as ort
    import tokenizers
    ort.disable_telemetry_events()
    for package, folder, version in ((onnx, WHEELS, '1.20.1'), (ort, PY.parent, '1.32.0'),
                                     (np, PY.parent, '2.5.5'), (tokenizers, LAB/'aux', '0.22.2')):
        check(package.__version__ == version and Path(package.__file__).resolve().parent.parent == folder,
              'Unexpected package')
    model = work/'graph'/GRAPH.name
    model.parent.mkdir()
    convert(onnx, model)
    graph_digest = sha(model)
    tokenizer = tokenizers.Tokenizer.from_file(str(TOKENIZER))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    cases, coverage = examples(np, tokenizer)
    reference(np, session(ort, GRAPH, False), cases)
    gc.collect()
    # Keep weights out of the export folder. Check a temporary byte-identical graph copy.
    with tempfile.TemporaryDirectory(dir=work) as staging:
        staged = Path(staging)/GRAPH.name
        shutil.copyfile(model, staged)
        blob = staged.with_name(BLOB.name)
        shutil.copyfile(BLOB, blob)
        check(sha(staged) == graph_digest and sha(blob).hex() == PINS[BLOB], 'Staged copy mismatch')
        onnx.checker.check_model(str(staged))
        comparison = compare(np, session(ort, staged, True), cases)
        gc.collect()
    write(work/'comparison.json', comparison)
    check(comparison['pass_cpu'], 'CPU comparison failed')
    archive = work/'cases.npz'
    check(all(x.dtype in (np.int64, np.float32) and np.isfinite(x).all() for x in cases.values()),
          'Unexpected test array')
    with archive.open('xb') as out:
        np.savez(out, allow_pickle=False, **cases)
    with np.load(archive, allow_pickle=False) as read:
        check(set(read.files) == cases.keys() and all(np.array_equal(read[k], v)
              and read[k].dtype == v.dtype for k, v in cases.items()), 'Archive round trip')
    files = {path.relative_to(work).as_posix(): dict(bytes=path.stat().st_size, sha256=sha(path).hex())
             for path in (model, archive, work/'comparison.json')}
    check(files['graph/fp32.onnx']['sha256'] == graph_digest.hex(), 'Graph changed during verification')
    write(work/'result.json', dict(pass_cpu=True, files=files, length=LENGTH, pad=PAD, layers=LAYERS,
                                   count=len(cases['lengths']), course=coverage,
                                   pins={path.name: digest for path, digest in PINS.items()},
                                   onnx=onnx.__version__, onnxruntime=ort.__version__,
                                   probe_sha256=sha(HERE/'probe.py').hex(),
                                   script_sha256=sha(Path(__file__).resolve()).hex()))


def run():
    probe.resources(probe.JOB_GIB + probe.RESERVE_GIB)
    work = Path(tempfile.mkdtemp(prefix='rai-mask-', dir=LAB))
    print(work, flush=True)
    win = Path(os.environ['SystemRoot'])
    env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS')}
    env.update({k: str(work) for k in ('TEMP', 'TMP', 'USERPROFILE', 'HOME', 'APPDATA', 'LOCALAPPDATA')})
    env.update(PATH=f'{PY.parent};{win/"System32"};{win}', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2',
               TOKENIZERS_PARALLELISM='false', DO_NOT_TRACK='1', HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
               HTTP_PROXY='http://127.0.0.1:1', HTTPS_PROXY='http://127.0.0.1:1', ALL_PROXY='http://127.0.0.1:1')
    with (work/'worker.log').open('xb') as log:
        proc = subprocess.Popen([str(PY), '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()), '--worker'],
                                cwd=work, env=env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            probe.supervise(proc, 300)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    print((work/'result.json').read_text('utf8'))
    print('result.json SHA256', sha(work/'result.json').hex())
    print('probe.py --masked', work.name, sha(work/'graph/fp32.onnx').hex(), sha(work/'cases.npz').hex())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='Check metadata only, without inference')
    mode.add_argument('--live', action='store_true', help='Convert and verify under CPU supervision')
    mode.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        cwd = Path.cwd().resolve()
        job = ct.c_int()
        check(cwd.parent == LAB and cwd.name.startswith('rai-mask-') and sys.stdin.buffer.readline() == b'go\n'
              and ct.windll.kernel32.IsProcessInJob(ct.c_void_p(-1), None, ct.byref(job)) and job.value,
              'Expected a supervised launch')
        prepare(cwd)
    else:
        validate(False)
        if args.live:
            run()
        else:
            print('Metadata verified. No weight, graph, tokenizer or journal load.')
