"""Export an already fitted CPU ModernBERT and its three unnormalized heads.

Single unpadded int64 input_ids row, 1..160 tokens. Each ONNX file needs
its sibling .bin. Use the same verified tokenizer and word alignment as fit.
No pretrained model or tokenizer is deserialized by this exporter.
The caller supplies the trusted local modules in eval mode and the batch
function from roles.py. No Torch tracing, custom operators or pickle.
"""
import gc
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
from time import perf_counter


ROOT = Path(__file__).resolve().parents[2]
LIMIT = 160
OUTPUTS = ('p', 'a', 't')


def _digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def _reference(module, frame, batch):
    """Capture the installed implementation's position and mask conventions."""
    import numpy as np
    import torch

    cfg = module.config
    if (cfg._attn_implementation != 'eager' or cfg.hidden_activation != 'gelu'
            or cfg.max_position_embeddings < LIMIT
            or cfg.hidden_size % (2 * cfg.num_attention_heads)
            or len(module.layers) != cfg.num_hidden_layers):
        raise ValueError('Unsupported ModernBERT configuration')
    for model in (module, frame):
        if (any(m.training for m in model.modules()) or
                any(p.device.type != 'cpu' or p.dtype != torch.float32 for p in model.parameters())):
            raise ValueError('Expected eval mode and CPU float32 parameters')

    tables = {}
    def capture(layer, args, kwargs):
        kind = layer.attention_type
        if kind in tables:
            return
        mask = kwargs['attention_mask']
        if mask is not None:
            # Broadcast only no-padding masks, then crop both axes in ONNX.
            m = mask.detach().numpy()
            if m.dtype != np.float32 or m.ndim != 4 or np.isnan(m).any() or (m > 0).any():
                raise ValueError('Expected an additive attention mask')
            m = np.broadcast_to(m, (1, 1, LIMIT, LIMIT))
            mask = np.maximum(m, np.finfo('f').min) if np.any(m) else None
        cos, sin = (v.detach().numpy()[:, None] for v in kwargs['position_embeddings'])
        expected = (1, 1, LIMIT, cfg.hidden_size // cfg.num_attention_heads)
        if cos.shape != expected or sin.shape != expected:
            raise ValueError('Unexpected rotary embedding dimensions')
        tables[kind] = cos, sin, mask

    def evaluate(x):
        if (x.ndim != 2 or x.shape[0] != 1 or not 1 <= x.shape[1] <= LIMIT
                or x.dtype != torch.long or x.device.type != 'cpu'
                or x.eq(cfg.pad_token_id).any()):
            raise ValueError('Expected one unpadded token sequence')
        h = module(input_ids=x, attention_mask=x.ne(cfg.pad_token_id).long()).last_hidden_state
        return x.numpy(), tuple(y.detach().numpy() for y in frame(h))

    # Fixtures probe the numerical implementation only, never task quality.
    cases = []
    with torch.inference_mode():
        for text in ('окно', 'сегодня в пруду отразилось облако',
                     'мы встали пораньше чтобы успеть на первую электричку до озера'):
            x, (alignment,) = batch([text])
            if len(alignment) != x.shape[1]:
                raise ValueError('Invalid token alignment')
            cases.append(evaluate(x))
        bank = torch.cat([torch.from_numpy(row) for row, _ in cases], dim=1)
        longest = bank.repeat(1, LIMIT // bank.shape[1] + 1)[:, :LIMIT].contiguous()
        handles = []
        try:
            for layer in module.layers:
                handles.append(layer.register_forward_pre_hook(capture, with_kwargs=True))
            cases.append(evaluate(longest))
        finally:
            for hook in handles:
                hook.remove()
        sizes = {1, 2, 7, 31, 63, 64, 65, 127, 128, 129, 159}
        for kind, (_, _, mask) in tables.items():
            if mask is not None:
                edge = int(np.count_nonzero(mask[0, 0, 0] == 0))
                sizes.update((edge - 1, edge, edge + 1))
        for n in sorted(s for s in sizes if 0 < s < LIMIT):
            cases.append(evaluate(longest[:, :n]))
    return tables, cases


class _Builder:
    """Plain opset 17 graph. Keep large weights out of the graph protobuf."""
    def __init__(self, stream, quantized):
        import numpy as np
        import onnx
        self.np, self.onnx = np, onnx
        self.stream, self.quantized = stream, quantized
        self.nodes, self.constants = [], []

    def constant(self, value, *, external=False):
        np, onnx = self.np, self.onnx
        name = f'w{len(self.constants)}'
        if hasattr(value, 'detach'):
            value = value.detach().numpy()
        a = np.asarray(value, dtype=np.int64 if isinstance(value, list) else None)
        if not external:
            tensor = onnx.numpy_helper.from_array(a, name)
        else:
            if a.dtype not in (np.float32, np.int8):
                raise ValueError('Unexpected matrix type')
            tensor = onnx.TensorProto()
            tensor.name = name
            tensor.data_type = onnx.TensorProto.INT8 if a.dtype == np.int8 else onnx.TensorProto.FLOAT
            tensor.dims.extend(a.shape)
            tensor.data_location = onnx.TensorProto.EXTERNAL
            f = self.stream
            f.write(bytes(-f.tell() % 4096))
            offset = f.tell()
            f.write(memoryview(np.ascontiguousarray(a)).cast('B'))
            if f.tell() != offset + a.nbytes:
                raise OSError('Incomplete external weight')
            for key, val in (('location', Path(f.name).name), ('offset', offset), ('length', a.nbytes)):
                entry = tensor.external_data.add()
                entry.key, entry.value = key, str(val)
        self.constants.append(tensor)
        return name

    def op(self, kind, *inputs, count=1, **attrs):
        names = [f'n{len(self.nodes)}_{i}' for i in range(count)]
        self.nodes.append(self.onnx.helper.make_node(kind, inputs, names, name=names[0], **attrs))
        return names[0] if count == 1 else names

    def matrix(self, weight, *, embedding=False):
        """Symmetric INT8 per output channel or per vocabulary row."""
        np = self.np
        a = weight.detach().numpy()
        if self.quantized:
            q = np.empty(a.shape, dtype=np.int8)
            scales = np.empty((len(a), 1), dtype=np.float32)
        # Bound transient storage even for a large vocabulary.
        for start in range(0, len(a), 512):
            step = slice(start, start + 512)
            part = a[step]
            if not np.isfinite(part).all():
                raise ValueError('Nonfinite parameter')
            if self.quantized:
                scale = np.abs(part).max(axis=1, keepdims=True) / np.float32(127)
                scale[scale == 0] = 1
                scales[step] = scale
                q[step] = np.rint(part / scale).clip(-127, 127).astype(np.int8)
        if self.quantized:
            a = q
            factor = self.constant(scales if embedding else scales[:, 0])
        else:
            factor = None
        return self.constant(a if embedding else a.T, external=True), factor

    def linear(self, x, layer, *, head=False):
        op = self.op
        if head:
            y = op('MatMul', x, self.constant(layer.weight.detach().numpy().T))
        else:
            weight, scales = self.matrix(layer.weight)
            if self.quantized:
                values, scale, zero = op('DynamicQuantizeLinear', x, count=3)
                dots = op('MatMulInteger', values, weight, zero, self.constant(self.np.int8(0)))
                y = op('Mul', op('Cast', dots, to=self.onnx.TensorProto.FLOAT), op('Mul', scale, scales))
            else:
                y = op('MatMul', x, weight)
        return y if layer.bias is None else op('Add', y, self.constant(layer.bias))

    def norm(self, x, layer):
        import torch
        if isinstance(layer, torch.nn.Identity):
            return x
        args = [x, self.constant(layer.weight)]
        if layer.bias is not None:
            args.append(self.constant(layer.bias))
        return self.op('LayerNormalization', *args, axis=-1, epsilon=float(layer.eps))

    def block(self, x, layer, position, heads, width):
        op, c = self.op, self.constant
        cos, sin, mask = position
        dim = width // heads
        def attention_input(y):
            return op('Transpose', op('Reshape', y, c([1, -1, heads, dim])), perm=[0, 2, 1, 3])
        def rotated(y):
            a, b = op('Split', y, axis=-1, count=2)
            half = op('Concat', op('Neg', b), a, axis=-1)
            return op('Add', op('Mul', y, cos), op('Mul', half, sin))
        packed = self.linear(self.norm(x, layer.attn_norm), layer.attn.Wqkv)
        q, k, v = map(attention_input, op('Split', packed, count=3, axis=-1))
        scores = op('MatMul', rotated(q), op('Transpose', rotated(k), perm=[0, 1, 3, 2]))
        scores = op('Mul', scores, c(self.np.float32(dim**-.5)))
        if mask is not None:
            scores = op('Add', scores, mask)
        result = op('MatMul', op('Softmax', scores, axis=-1), v)
        result = op('Reshape', op('Transpose', result, perm=[0, 2, 1, 3]), c([1, -1, width]))
        x = op('Add', x, self.linear(result, layer.attn.Wo))
        pair = self.linear(self.norm(x, layer.mlp_norm), layer.mlp.Wi)
        base, gate = op('Split', pair, axis=-1, count=2)
        erf = op('Erf', op('Div', base, c(self.np.float32(2**.5))))
        gelu = op('Mul', op('Mul', base, c(self.np.float32(.5))), op('Add', erf, c(self.np.float32(1))))
        return op('Add', x, self.linear(op('Mul', gelu, gate), layer.mlp.Wo))

    def build(self, module, frame, tables):
        onnx, op, c = self.onnx, self.op, self.constant
        cfg = module.config
        ids = 'input_ids'
        size = op('Shape', ids, start=1)
        positions = {}
        for kind, (cos, sin, mask) in tables.items():
            def crop(a):
                return op('Slice', c(a), c([0]), size, c([2]))
            if mask is not None:
                mask = op('Slice', c(mask), c([0, 0]), op('Concat', size, size, axis=0), c([2, 3]))
            positions[kind] = crop(cos), crop(sin), mask
        weight, scales = self.matrix(module.embeddings.tok_embeddings.weight, embedding=True)
        x = op('Gather', weight, ids, axis=0)
        if self.quantized:
            x = op('Mul', op('Cast', x, to=onnx.TensorProto.FLOAT), op('Gather', scales, ids, axis=0))
        x = self.norm(x, module.embeddings.norm)
        for layer in module.layers:
            x = self.block(x, layer, positions[layer.attention_type], cfg.num_attention_heads, cfg.hidden_size)
        x = self.norm(x, module.final_norm)
        head = op('Gather', x, c(self.np.int64(0)), axis=1)
        for label, h, layer in zip(OUTPUTS, (x, head, head), (frame.parts, frame.agent, frame.scope), strict=True):
            result = self.linear(h, layer, head=True)
            self.nodes.append(onnx.helper.make_node('Identity', [result], [label]))
        info = onnx.helper.make_tensor_value_info
        outputs = [info(label, onnx.TensorProto.FLOAT, shape) for label, shape in
                   zip(OUTPUTS, ([1, 'tokens', 5], [1, 3], [1, 5]), strict=True)]
        graph = onnx.helper.make_graph(self.nodes, 'ActorRoles',
                                       [info(ids, onnx.TensorProto.INT64, [1, 'tokens'])],
                                       outputs, self.constants)
        return onnx.helper.make_model(graph, ir_version=9, opset_imports=[onnx.helper.make_opsetid('', 17)])


def _compare(path, cases):
    """Compare raw heads to eager PyTorch. Times exclude tokenization and fit."""
    import numpy as np
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    start = perf_counter()
    runtime = ort.InferenceSession(str(path), sess_options=options, providers=['CPUExecutionProvider'])
    load_ms = 1000 * (perf_counter() - start)
    if (runtime.get_providers() != ['CPUExecutionProvider']
            or [i.name for i in runtime.get_inputs()] != ['input_ids']
            or [v.name for v in runtime.get_outputs()] != list(OUTPUTS)):
        raise ValueError('Unexpected inference contract')
    heads = {k: dict(max_abs=0., changed=0, total=0) for k in OUTPUTS}
    timings = []
    for x, reference in cases:
        feed = {'input_ids': x}
        values = runtime.run(None, feed)
        for name, old, new in zip(OUTPUTS, reference, values, strict=True):
            if (old.shape != new.shape or new.dtype != np.float32
                    or not np.isfinite(old).all() or not np.isfinite(new).all()):
                raise ValueError(f'Invalid logits for head {name}')
            row = heads[name]
            row['max_abs'] = max(row['max_abs'], float(np.max(np.abs(old - new))))
            row['changed'] += int(np.count_nonzero(old.argmax(-1) != new.argmax(-1)))
            row['total'] += int(np.prod(old.shape[:-1]))
        elapsed = []
        for _ in range(3):
            start = perf_counter()
            runtime.run(None, feed)
            elapsed.append(1000 * (perf_counter() - start))
        timings.append(dict(tokens=x.shape[1], median_ms=round(median(elapsed), 4)))
    return dict(load_ms=round(load_ms, 2), heads=heads, warm=timings)


def export(module, frame, batch, path):
    """Write FP32 and dynamic INT8 graphs to a new or empty local directory.

    The success marker is report.json. Never use a partial export. The INT8
    comparison measures drift, not a quality threshold or an authorization.
    """
    path = Path(path).absolute()
    local = ROOT / '.local'
    resolved = path.resolve()
    if (path != resolved or not resolved.is_relative_to(local) or resolved == local
            or not path.parent.is_dir()):
        raise ValueError('Use an unredirected folder below .local')
    path.mkdir(exist_ok=True)
    if not path.is_dir() or any(path.iterdir()):
        raise ValueError('The export directory must be empty')

    import onnx
    import onnxruntime as ort
    import torch

    tables, cases = _reference(module, frame, batch)
    report = dict(onnx=onnx.__version__, onnxruntime=ort.__version__, torch=torch.__version__,
                  opset=17, tokens_max=LIMIT, threads=2, heads=list(OUTPUTS))
    for name in ('fp32', 'int8'):
        blob = path / (name + '.bin')
        model = path / (name + '.onnx')
        with blob.open('xb') as data:
            graph = _Builder(data, name == 'int8').build(module, frame, tables)
        with model.open('xb') as stream:
            stream.write(graph.SerializeToString())
        del graph
        onnx.checker.check_model(str(model))
        result = _compare(model, cases)
        gc.collect()
        result['files'] = {p.name: dict(bytes=p.stat().st_size, sha256=_digest(p)) for p in (model, blob)}
        report[name] = result
        print(name, json.dumps(result, sort_keys=True), flush=True)
        # A wrong FP32 graph is not a valid reference for quantization.
        if name == 'fp32' and any(v['max_abs'] > 1e-3 or v['changed'] for v in result['heads'].values()):
            raise ValueError('FP32 export diverges from eager inference')
    with (path / 'report.json').open('x', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
    return report
