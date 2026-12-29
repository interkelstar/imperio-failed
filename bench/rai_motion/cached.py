"""Counter witness for the measured, digest-checked VAIML partition."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time
import psutil
import pywintypes  # Load the private pywin32 runtime before the PDH extension.
import win32pdh as pdh

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'.local'
PY = LAB/'rai/py/python.exe'


def monitor(proc, pid):
    child = psutil.Process(pid)
    assert child.ppid()==proc.pid and Path(child.exe())==PY
    names = pdh.EnumObjectItems(None,None,'GPU Engine',pdh.PERF_DETAIL_WIZARD)[1]
    q = pdh.OpenQuery()
    peaks=Counter()
    try:
        queries={name:pdh.AddCounter(q,rf'\GPU Engine({name})\Utilization Percentage')
                 for name in set(names) if name.startswith(f'pid_{pid}_') and 'Compute' in name}
        if queries:
            pdh.CollectQueryData(q)
            for _ in range(18):
                time.sleep(.25)
                if not child.is_running():
                    break
                pdh.CollectQueryData(q)
                for name,query in queries.items():
                    try:
                        value=pdh.GetFormattedCounterValue(query,pdh.PDH_FMT_DOUBLE)[1]
                    except (pdh.error,pdh.counter_status_error):
                        continue
                    peaks[name]=max(peaks[name],value)
    finally:
        pdh.CloseQuery(q)
    return dict(peaks)


def main():
    with subprocess.Popen([PY,'-I','-B','-X','utf8','-X','faulthandler',
                           Path(__file__).with_name('probe.py'),'--cached'],
                          stdout=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        first=proc.stdout.readline().strip()
        print(first,flush=True)
        work=Path(first)
        assert work.parent==LAB and work.name.startswith('rai-motion-') and work.resolve()==work
        signal=work/'active.pid'
        until=time.monotonic()+80
        peaks={}
        while proc.poll() is None and time.monotonic()<until:
            if signal.is_file() and signal.stat().st_size:
                peaks=monitor(proc,int(signal.read_text('ascii')))
                print('PID compute peaks',peaks,flush=True)
                break
            time.sleep(.1)
        output,_=proc.communicate(timeout=90)
        print(output[:180])
        if proc.returncode:
            raise SystemExit(proc.returncode)
        (work/'compute.json').write_text(json.dumps(peaks,allow_nan=False),'ascii')
        r=json.loads((work/'result.json').read_bytes())
        print(r['variable'])
        if not any('_0x000153e1_' in k.lower() and v>0 for k,v in peaks.items()):
            raise SystemExit(2)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and not sys.flags.optimize
    assert sys.argv[1:]==['--live']
    main()
