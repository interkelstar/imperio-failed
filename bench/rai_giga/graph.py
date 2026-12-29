"""Static opset 17 lowering of middle.fixed for the pinned FP32 checkpoint."""
from collections import Counter
from math import prod


def build(onnx, builder, stack, inputs, outputs):
    """Keep weights out of the protobuf and make every shape a constant."""
    import torch

    h, fp = onnx.helper, onnx.TensorProto.FLOAT
    c, op, linear = builder.constant, builder.op, builder.linear
    scalar = lambda x: c(builder.np.float32(x))
    reshape = lambda x, *shape: op('Reshape', x, c(list(shape)))
    heads = lambda x: op('Transpose', reshape(x, 1, 18, 16, 32), perm=[0, 2, 1, 3])
    tail = lambda x, axis: op('Slice', x, c([16]), c([18]), c([axis]))
    cos = reshape('cosine', 1, 18, 16, 1)
    sin = reshape('sine', 1, 18, 16, 1)

    def rotate(x):
        # Fold the singleton batch into heads to stay at rank four.
        pair = reshape(heads(x), 16, 18, 16, 2)
        a, b = op('Split', pair, count=2, axis=3)
        left = op('Sub', op('Mul', a, cos), op('Mul', b, sin))
        right = op('Add', op('Mul', a, sin), op('Mul', b, cos))
        return reshape(op('Concat', left, right, axis=3), 1, 16, 18, 32)

    def norm(x, module):
        mean = op('ReduceMean', op('Mul', x, x), axes=[-1], keepdims=1)
        scale = op('Reciprocal', op('Sqrt', op('Add', mean, scalar(module.eps))))
        return op('Mul', op('Mul', x, scale), c(module.weight))

    assert len(stack.layers) == 11 and not any(m.training for m in stack.modules())
    weight = (stack.proj.weight.detach() * stack.proj.weight_scale).numpy()
    assert weight.shape == (1024, 1536) and builder.np.isfinite(weight).all()
    start = reshape('frame', 1, 2, 1536)
    x = op('MatMul', start, c(weight.T, external=True))
    bypass = op('Mul', x, c(stack.residual_scales[0]))
    x = op('Mul', x, c(stack.input_scale))
    histories = op('Split', 'history', count=11, axis=0)
    chunks = []
    for i, layer in enumerate(stack.layers):
        ff, attn = layer.feed_forward1, layer.self_attn
        assert isinstance(ff.activation, torch.nn.SiLU)
        residual = x
        hidden = linear(x, ff.in_proj)
        hidden = op('Mul', hidden, op('Sigmoid', hidden))
        x = op('Add', x, linear(hidden, ff.out_proj))
        chunks.append(op('Concat', residual, x, axis=0))
        old_qk, old_vg = op('Split', reshape(histories[i], 2, 16, 1024), count=2, axis=0)
        qk = norm(op('Concat', old_qk, residual, axis=1), attn.in_norm)
        vg = op('Concat', old_vg, x, axis=1)
        query, key = op('Split', linear(qk, attn.qk_in_proj), count=2, axis=2)
        value, gate_in, gate_out = op('Split', linear(vg, attn.vg_in_proj), count=3, axis=2)
        value = heads(op('Mul', value, op('Sigmoid', gate_in)))
        query = op('Mul', tail(rotate(query), 2), scalar(32 ** -0.5))
        scores = op('MatMul', query, op('Transpose', rotate(key), perm=[0, 1, 3, 2]))
        probs = op('Softmax', op('Add', scores, 'mask'), axis=-1)
        attention = op('Transpose', op('MatMul', probs, value), perm=[0, 2, 1, 3])
        output = op('Mul', reshape(attention, 1, 2, 512), op('Sigmoid', tail(gate_out, 1)))
        x = op('Add', x, linear(output, attn.out_proj))
        x = norm(op('Add', residual, op('Mul', scalar(.25), op('Sub', x, residual))), layer.norm)
        bypass = op('Add', bypass, op('Mul', c(stack.residual_scales[i+1]), x))

    encoded = op('Add', start, op('MatMul', bypass, c(weight, external=True)))
    for name, result in (('encoded', encoded), ('append', op('Concat', *chunks, axis=0))):
        builder.nodes.append(h.make_node('Reshape', [result, c(list(outputs[name]))], [name], name=name))

    def ports(schema):
        return [h.make_tensor_value_info(k, fp, shape) for k, shape in schema.items()]

    graph = h.make_graph(builder.nodes, 'ZapformerMiddle', ports(inputs), ports(outputs), builder.constants)
    model = h.make_model(graph, opset_imports=[h.make_opsetid('', 17)], ir_version=9)
    return onnx.shape_inference.infer_shapes(model, check_type=True, strict_mode=True)


def validate(onnx, path, inputs, outputs):
    """Validate all external references before the checker or ORT opens the blob."""
    model = onnx.load_model(str(path), load_external_data=False)
    graph, tp = model.graph, onnx.TensorProto
    assert graph.name == 'ZapformerMiddle' and model.ir_version == 9
    assert [(op.domain, op.version) for op in model.opset_import] == [('', 17)]
    assert not model.functions and not graph.sparse_initializer
    for actual, schema in ((graph.input, inputs), (graph.output, outputs)):
        assert [(a.name, tuple(d.dim_value for d in a.type.tensor_type.shape.dim),
                 a.type.tensor_type.elem_type) for a in actual] == [
                     (name, shape, tp.FLOAT) for name, shape in schema.items()]
    values = {a.name for a in graph.value_info}
    for a in graph.value_info:
        t = a.type.tensor_type
        assert t.elem_type == tp.FLOAT and t.HasField('shape')
        assert all(d.dim_value > 0 for d in t.shape.dim)
    assert {v for node in graph.node for v in node.output} == values | set(outputs)
    assert not any(node.domain for node in graph.node)
    kinds = Counter(node.op_type for node in graph.node)
    assert kinds['MatMul'] == 79 and kinds['Softmax'] == 11
    assert set(kinds) <= {'Add', 'Sub', 'Mul', 'MatMul', 'Softmax', 'ReduceMean', 'Sqrt',
                          'Reciprocal', 'Sigmoid', 'Split', 'Concat', 'Reshape', 'Slice', 'Transpose'}
    end = count = 0
    for t in graph.initializer:
        if t.data_location == tp.EXTERNAL:
            data = {field.key: field.value for field in t.external_data}
            size, start = int(data['length']), int(data['offset'])
            assert len(t.external_data) == len(data) == 3 and data['location'] == 'fp32.bin'
            assert t.data_type == tp.FLOAT and not t.raw_data and len(t.dims) == 2
            assert size == 4 * prod(t.dims) > 0 and start == (end + 4095) // 4096 * 4096
            end, count = start + size, count + 1
        else:
            assert not t.external_data and t.data_type in (tp.FLOAT, tp.INT64)
    assert count == 57 and path.with_name('fp32.bin').stat().st_size == end
    onnx.checker.check_model(str(path))
    return dict(ops=dict(kinds), matrices=count, bytes=end, nodes=len(graph.node))
