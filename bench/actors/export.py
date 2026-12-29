"""Reproduce the fixed Russian training run and export outside the desktop runtime."""
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import roles


def run():
    path = roles.ROOT/'.local'/f'frames-{time.time_ns()}'
    packages = roles.ROOT/'.local/actors-graph'
    assert packages.is_dir()
    sys.path.append(str(packages))
    path.mkdir()
    print(path,flush=True)
    def write(module,frame,batch):
        import portable
        print(portable.export(module,frame,batch,path),flush=True)
    roles.fit(roles.training(),'russian',export=write)


if __name__ == '__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    run()
