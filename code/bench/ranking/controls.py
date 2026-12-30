"""Post-run sanity checks for label alignment. No calibration or model changes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score as s


def main():
    sys.addaudithook(s.offline)
    for asset in s.FILES:
        s.verify(asset, s.ROOT/Path(asset).name)
    for name, create in [('mini', lambda: s.Bi(False)), ('e5', lambda: s.Bi(True)),
                         ('q8', lambda: s.Cross(s.ROOT/'model_quint8_avx2.onnx')),
                         ('f32', lambda: s.Cross(s.ROOT/'model.onnx'))]:
        model = create()
        exact = 0
        for i, index in enumerate((0, 5, 12, 16, 24)):
            case = s.CASES[index]
            expected = case.choices[case.target]
            unrelated = [s.CASES[j].choices[0] for j in (32, 11, 28, 21)]
            unrelated.insert(i, expected)
            exact += int(model.score(expected, unrelated).argmax() == i)
            values = model.score(case.speech, case.choices)
            print(name, index, 'expected', case.target, 'winner', values.argmax(),
                  [round(float(x), 2) for x in values])
        print(name, 'positive controls', exact, 'of 5')
        del model


if __name__ == '__main__':
    main()
