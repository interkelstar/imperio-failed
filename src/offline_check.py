"""Sample local transport during startup, text and image inference, and teardown."""
import psutil,time,threading,ipaddress
from local_ai import Engine
from pathlib import Path
from health import sample
from preferences import Prefs
from residency import pool
stop=threading.Event()
stats=dict(samples=0,external=0,nonlocal_listeners=0)
def monitor():
    while not stop.wait(.04):
        engine=pool.engine
        processes=[psutil.Process()]
        if engine:
            try:
                processes.append(psutil.Process(engine.proc.pid))
            except psutil.Error:
                pass
        for proc in processes:
            try:
                for c in proc.net_connections('tcp'):
                    if c.raddr and not ipaddress.ip_address(c.raddr.ip).is_loopback:
                        stats['external']+=1
                    if c.status=='LISTEN' and not ipaddress.ip_address(c.laddr.ip).is_loopback:
                        stats['nonlocal_listeners']+=1
                stats['samples']+=1
            except psutil.NoSuchProcess:
                pass
worker=threading.Thread(target=monitor)
worker.start()
try:
    pool.prime()
    print(sample(Prefs()),flush=True)
    time.sleep(2)
finally:
    pool.release()
    stop.set()
    worker.join()
print(stats)
assert stats['samples']>20 and not stats['external'] and not stats['nonlocal_listeners']
