"""Measured private memory, cache erasure and verifier equivalence. No input or UI."""
from pathlib import Path
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'finite'))
try:
    import parity
finally:
    sys.path.pop(0)
assert Path(parity.__file__).resolve()==HERE.parent/'finite/parity.py'
runtime = parity.runtime
CAP = 5120
EXTRA = 384


class Rows(runtime.Budget):
    """Smaller Job. Keep both active reserves plus a separate launch allowance."""
    def margins(self,launch=False):
        values = super().margins()
        if launch:
            if values['available'] < CAP+3072+EXTRA:
                self.fail('lazy_ram')
            if values['headroom'] < CAP+2048+EXTRA:
                self.fail('lazy_commit')
            self.cap = CAP
        return values


def main(args):
    assert args in (['--check'],['--smoke'],['--run']) and __debug__
    worker = runtime.launch
    def configure(argv, kw, exe, model):
        worker(argv, kw, exe, model)
        assert not set(argv).intersection(('--lazy-mode','-lzm','--override-tensor','--load-mode'))
        argv.extend(('--lazy-mode','on'))
        print('b13219 --lazy-mode on, private Job cap MiB', CAP, flush=True)

    with patch.object(runtime,'Budget',Rows), patch.object(runtime,'launch',configure):
        parity.main(args)


if __name__ == '__main__':
    main(sys.argv[1:])
