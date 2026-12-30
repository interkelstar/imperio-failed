"""Verify the job boundary with a single inert command. No model or SDK."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).parent))
from probe import LAB, PY, check, check_helper, supervise


def test():
    win=Path(os.environ['SystemRoot'])
    helper=check_helper(win)
    env=dict(SystemRoot=str(win),WINDIR=str(win),PATH=str(win/'System32'),ComSpec=helper)
    child="""
import sys, subprocess, os
assert sys.stdin.buffer.readline()==b'go\\n'
try:
    output=subprocess.check_output([os.environ['ComSpec'],'/d','/c','echo','local-check'],
                                    creationflags=subprocess.CREATE_NO_WINDOW)
except OSError as exc:
    print('helper',exc.winerror,flush=True)
    raise SystemExit(4)
assert output.strip()==b'local-check'
"""
    with tempfile.TemporaryDirectory(dir=LAB,prefix='map-smoke-') as work:
        for enabled in (False,True):
            process=subprocess.Popen([PY,'-I','-B','-X','utf8','-c',child],
                                     cwd=work,env=env,stdin=subprocess.PIPE,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                supervise(process,10,map_helper=enabled)
                check(enabled,'Expected single-process veto')
            except RuntimeError as err:
                if enabled or process.returncode!=4 or str(err)!='Worker failed, inspect the private log':
                    raise
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait()
                time.sleep(.15)


if __name__=='__main__':
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and Path(sys.executable)==PY,'Environment')
    test()
