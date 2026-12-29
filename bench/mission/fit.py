"""Fit the two arcs models and check the exported veto on training speech only."""
import argparse
import hashlib
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.local' / 'mission-dev'


def extract(trained, veto, np):
    rows = []
    for name in veto.MODELS:
        model, mean, std = trained[name]
        if model.training or model.linked != (name == 'linked'):
            raise ValueError('Unexpected training state')
        params = dict(model.state_dict(), mean=mean, std=std)
        parts = []
        for key, shape in veto.LAYOUT:
            a = params[key].detach().cpu().numpy()
            if key.startswith('needs.'):
                # graph.fit builds flags in (q, m) order. Keep only q.
                if a.shape != (2, *shape[1:]):
                    raise ValueError('Unexpected needs head')
                a = a[:1]
            if a.dtype != veto.F32 or a.shape != shape or not np.isfinite(a).all():
                raise ValueError(f'Unexpected parameter {name}.{key}')
            parts.append(a.ravel())
        rows.append(np.concatenate(parts))
    return np.stack(rows)


def verify(graph, trained, encoder, texts, candidate):
    """Compare every role and question probability, then the end-to-end decision."""
    if not texts:
        raise ValueError('Missing training speech')
    largest = 0.
    positives = 0
    for i, text in enumerate(sorted(texts)):
        tensor, = graph.encode(encoder, [text])
        votes = candidate._votes(tensor.numpy())
        expected = []
        for name, (roles, p) in zip(('flat', 'linked'), votes, strict=True):
            reference = graph.predict(trained[name], tensor)
            prob = reference['probs'][0]
            # graph.predict's aggregated need also accepts links or a lone flag.
            # Test the raw flag and token assignment independently instead.
            largest = max(largest, abs(prob - p))
            if (not abs(prob - p) <= 5e-5 or (prob >= .5) != (p >= .5)
                    or roles != reference['roles']):
                raise ValueError(f'Head mismatch at training index {i} for {name}')
            expected.append(prob >= .5 and 3 in reference['roles'])
        # Re-encode independently via the public, NumPy-only entry point.
        actual = candidate.predict(encoder, text)
        if actual is not all(expected):
            raise ValueError(f'Veto mismatch at training index {i}')
        positives += int(actual)
    print('training_parity', len(texts), 'model_checks', 2 * len(texts),
          'vetoes', positives, 'max_abs_question_probability_error', largest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit', action='store_true', required=True,
                        help='train and verify, then publish .local/mission-dev/veto.npy')
    parser.parse_args()
    if not __debug__:
        raise RuntimeError('The upstream data and E5 checks require asserts')
    sys.path.insert(0, str(HERE.parent / 'arcs'))
    # graph installs its offline audit hook and thread limits before loading
    # NumPy or Torch. Its encoder verifies the pinned E5 files before use.
    import graph
    sys.path.insert(0, str(HERE))
    import veto
    import numpy as np

    if (graph.SEED != 14703 or graph.data.ROLES[3] != 'q'
            or OUT.resolve() != OUT):
        raise RuntimeError('Unexpected training protocol or output path')
    OUT.mkdir(exist_ok=True)
    output = OUT / 'veto.npy'
    encoder, trained, texts = graph.train()
    weights = extract(trained, veto, np)
    temp = tempfile.NamedTemporaryFile(dir=OUT, suffix='.npy', delete=False)
    stage = Path(temp.name)
    try:
        with temp:
            np.lib.format.write_array(temp, weights, version=(1, 0), allow_pickle=False)
        digest = hashlib.sha256(stage.read_bytes()).hexdigest()
        candidate = veto.Veto.load(stage, digest)
        verify(graph, trained, encoder, texts, candidate)
        # Native Windows rename refuses an existing file. Never silently
        # replace an artifact used by a concurrent benchmark.
        try:
            stage.rename(output)
        except FileExistsError:
            if output.resolve() != output:
                raise
        veto.Veto.load(output, digest)
        print('seed', graph.SEED, 'path', output, 'sha256', digest)
    finally:
        stage.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
