"""Supply only the two prospective packaged graphs to the development wake test."""
from pathlib import Path
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(ROOT/'packaging')]
import vocabulary as assets
import waking_live as trial


def main(run,mode):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert trial.obs.APP == ROOT and mode in ('--check','--live')
    import desk_resident
    import onnxruntime as ort
    ort.disable_telemetry_events()
    home = (ROOT/'.local/delivery'/run).resolve(strict=True)
    assert home.parent==ROOT/'.local/delivery' and home.name.startswith('mapping-')
    paths = {}
    for key,(pin,binary) in assets.PINS.items():
        dest = home/'mapped/.local'/key
        assets.verify(dest,pin)
        assets.verify(dest.with_name('vocabulary.bin'),binary)
        paths[ROOT/'.local'/key] = dest
    native = ort.InferenceSession
    seen = []
    def load(f,*args,**kw):
        file = paths[Path(f)]
        seen.append(file)
        return native(str(file),*args,**kw)
    with patch.object(ort,'InferenceSession',load):
        trial.main([mode])
    assert seen == (list(paths.values()) if mode=='--live' else [])


if __name__ == '__main__':
    main(*sys.argv[1:])
