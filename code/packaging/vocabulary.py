"""Lossless build-time externalization of the two frozen vocabulary tensors."""
import hashlib
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
LOCAL = HERE.parent/'.local'
PINS = {
    'next-e5/model.onnx': (
        '03ea1ecc8c1ec690dbabbf19eb92c78d29dc159f1e997c76c2c3e75a41873f59',
        '5899f2f6ee71e85e12bb9f35063d486392cefa0d512e200ddf184fb9fcde8abb'),
    'labels/onnx/model_quint8_avx2.onnx': (
        '0b75b8769866bcabd40c630cd4dbb4e8f222fca203a3754c45897c6d29cdaa02',
        'fe7980f63974445c7571a6772f387236552e466671d3b76ebed0bf786578a623'),
}


def verify(file, expected):
    if file.resolve(strict=True) != file:
        raise ValueError('Unexpected redirect')
    with file.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
            raise ValueError(f'Unexpected model data in {file}')


def split(onnx, src, dest, expected):
    verify(src, expected)
    graph = onnx.load(src, load_external_data=False)
    initializers = graph.graph.initializer
    large = [t for t in initializers if len(t.raw_data) >= 16_000_000]
    if (len(large) != 1 or list(large[0].dims) != [250037,384]
            or any(t.external_data for t in initializers)):
        raise ValueError('Unexpected input layout')
    dest.parent.mkdir(parents=True, exist_ok=True)
    table = dest.with_name('vocabulary.bin')
    if dest.exists() or table.exists():
        raise FileExistsError('Refusing to overwrite staged assets')
    onnx.save_model(graph, dest, save_as_external_data=True, all_tensors_to_one_file=True,
                    location=table.name, size_threshold=16_000_000)
    first, second = PINS[src.relative_to(LOCAL).as_posix()]
    verify(dest, first)
    verify(table, second)
    # ONNX explicitly sets DEFAULT on re-import. The publisher leaves the
    # same zero enum absent. Restore that presence bit, then compare all fields.
    restored = onnx.load(dest)
    target, = (t for t in restored.graph.initializer if t.name == large[0].name)
    if target.data_location != onnx.TensorProto.DEFAULT:
        raise ValueError('Unresolved external vocabulary')
    target.ClearField('data_location')
    if restored != onnx.load(src):
        raise ValueError('Graph failed round trip')
    print(src.name, dest.stat().st_size, table.stat().st_size, 'verified', flush=True)


def main(output):
    # Private development dependency only. Never shipped or imported by the host.
    sys.path.append(str(LOCAL/'rai/inspect'))
    import onnx
    if onnx.__version__ != '1.22.0':
        raise ValueError('Unexpected ONNX build dependency')
    root = output.parent.resolve(strict=True)
    if output.name not in ('app', 'Проверка Imperio', 'mapped') or output.resolve() != root/output.name:
        raise ValueError('Unexpected stage')
    if root.parent != LOCAL/'delivery' or not root.name.startswith(('release-', 'host-', 'mapping-')):
        raise ValueError('Use a new private stage')
    weights = json.loads((HERE/'weights.json').read_bytes())
    for name in PINS:
        split(onnx, LOCAL/name, output/'.local'/name, weights[name])


if __name__ == '__main__':
    main(Path(sys.argv[1]))
