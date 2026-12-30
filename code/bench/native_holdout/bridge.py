"""Supply stderr only to the development voice child of a windowed test process."""
from pathlib import Path
import os
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCORE = HERE / 'score.py'
EXE = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio/bin/Imperio.exe'
if (not sys.flags.isolated or not sys.dont_write_bytecode or not sys.argv[1:2] == ['--subject']
        or Path(sys.executable).resolve() != EXE):
    raise SystemExit('Installed windowed subject only')
original = subprocess.check_output


def voice_pipe(cmd, **kwargs):
    if cmd == [ROOT/'.local/py/python.exe', '-I', '-B', '-X', 'utf8', HERE/'sound.py', '--render']:
        subprocess.check_output = original
        kwargs.update(stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    return original(cmd, **kwargs)


subprocess.check_output = voice_pipe
runpy.run_path(str(SCORE), run_name='__main__')
