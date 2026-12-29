"""Replay a previously authenticated synthetic fixture with any ORT session.

The caller checks the manifest and all file digests before loading anything.
No framework, model loader, compilation or device selection in this module.
"""
from math import ceil, prod
from statistics import median
from time import perf_counter_ns
from zipfile import ZIP_STORED, ZipFile


INPUTS = dict(frame=(1, 4, 768), history=(11, 2, 16, 1024),
              cosine=(1, 1, 18, 16), sine=(1, 1, 18, 16), mask=(1, 1, 2, 18))
OUTPUTS = dict(encoded=(1, 4, 768), append=(11, 2, 2, 1024))
CASES, ATOL, RTOL = 44, 1e-3, 1e-4


def require(ok, label):
    if not ok:
        raise ValueError(label)


def shift(history, append):
    import numpy as np
    return np.concatenate((history[:, :, 2:], append), axis=2)


def load(path):
    """Read plain numeric arrays only. Validate every stored input history."""
    import numpy as np

    schema = {k: (np.float32, (CASES, *shape)) for k, shape in (INPUTS | OUTPUTS).items()}
    schema.update({k: (np.int64, (CASES,)) for k in ('position', 'valid')})
    with ZipFile(path) as archive:
        require(sorted(archive.namelist()) == sorted(k + '.npy' for k in schema), 'Fixture fields')
        for key, (dtype, shape) in schema.items():
            item = archive.getinfo(key + '.npy')
            size = prod(shape) * np.dtype(dtype).itemsize
            require(item.compress_type == ZIP_STORED and size < item.file_size <= size + 512,
                    'Fixture encoding')
    with np.load(path, allow_pickle=False) as data:
        cases = {k: data[k] for k in schema}
    for k, (dtype, shape) in schema.items():
        a = cases[k]
        require(a.dtype == dtype and a.shape == shape and a.flags.c_contiguous
                and np.isfinite(a).all(), 'Bad fixture tensor ' + k)
        a.setflags(write=False)

    history = np.zeros(INPUTS['history'], dtype=np.float32)
    for i in range(CASES):
        pos, valid = i // 4 * 4, i % 4 + 1
        require(cases['position'][i] == pos and cases['valid'][i] == valid, 'Wrong fork order')
        require(not cases['frame'][i, :, valid:].any(), 'Nonzero frame padding')
        require(np.array_equal(cases['history'][i], history), 'Wrong initial history')
        # Reconstruct the window in frame coordinates, independently of grids().
        keys = np.arange(pos - 32, pos + 4, 2)
        for q in range(2):
            visible = (keys >= max(0, pos + 2*q - 32)) & (keys < pos + valid)
            bias = np.where(visible, 0., -10000.)
            require(np.array_equal(cases['mask'][i, 0, 0, q], bias), 'Incorrect window')
        if valid == 4:
            history = shift(history, cases['append'][i])
    return cases


def check_schema(runtime):
    for observed, expected in ((runtime.get_inputs(), INPUTS), (runtime.get_outputs(), OUTPUTS)):
        require([(v.name, tuple(v.shape), v.type) for v in observed] ==
                [(k, shape, 'tensor(float)') for k, shape in expected.items()], 'Wrong static ABI')


def compare(value, expected):
    import numpy as np

    require(isinstance(value, np.ndarray) and value.dtype == np.float32
            and value.shape == expected.shape and np.isfinite(value).all(), 'Invalid FP32 output')
    error = np.abs(value - expected)
    return dict(max_abs=float(error.max()), failed=int(np.count_nonzero(
        error > ATOL + RTOL * np.abs(expected))))


def series(runtime, cases, feedback):
    import numpy as np

    running = np.zeros(INPUTS['history'], dtype=np.float32)
    rows = []
    for i in range(CASES):
        feed = {key: cases[key][i] for key in INPUTS}
        if feedback:
            feed['history'] = running
        start = perf_counter_ns()
        encoded, append = runtime.run(None, feed)
        elapsed = perf_counter_ns() - start
        errors = dict(encoded=compare(encoded, cases['encoded'][i]),
                      append=compare(append, cases['append'][i]))
        start = perf_counter_ns()
        updated = shift(feed['history'], append)
        update = perf_counter_ns() - start
        expected = shift(cases['history'][i], cases['append'][i])
        errors['history'] = compare(updated, expected)
        valid = int(cases['valid'][i])
        rows.append(dict(position=int(cases['position'][i]), valid=valid, run_ns=elapsed,
                         shift_ns=update, errors=errors,
                         passed=all(v['failed'] == 0 for v in errors.values())))
        if feedback and valid == 4:
            running = updated

    def timing(key):
        values = sorted(r[key] / 1e6 for r in rows)
        return dict(median_ms=median(values), p95_ms=values[ceil(.95 * len(values))-1],
                    max_ms=values[-1], first_ms=rows[0][key] / 1e6)

    return dict(passed=all(r['passed'] for r in rows), failed_cases=sum(not r['passed'] for r in rows),
                max_abs={k: max(r['errors'][k]['max_abs'] for r in rows) for k in rows[0]['errors']},
                run=timing('run_ns'), shift=timing('shift_ns'), rows=rows)


def verify(runtime, cases):
    """Run each state twice, with reference history and with actual feedback."""
    check_schema(runtime)
    direct = series(runtime, cases, False)
    rollout = series(runtime, cases, True)
    return dict(passed=direct['passed'] and rollout['passed'], atol=ATOL, rtol=RTOL,
                direct=direct, rollout=rollout)
