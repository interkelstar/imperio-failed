"""Same synthetic PNG, limit and question as rai_worker."""
from local_ai import Engine
from pathlib import Path
import psutil,time,json
for load in range(2):
    started=time.perf_counter()
    server=Engine()
    try:
        boot=round(1000*(time.perf_counter()-started))
        proc=psutil.Process(server.proc.pid)
        print('PID',proc.pid,flush=True)
        for turn in range(2 if not load else 1):
            t=proc.cpu_times()
            answer=server.ask('Which offer is least expensive? Give only name and price.',
                              Path('.local/prices.png').read_bytes(),16)
            end=proc.cpu_times()
            print(json.dumps(dict(backend='flm',load=load,turn=turn,server_ms=boot,
                     total_ms=server.ms,answer=answer,rss=proc.memory_info().rss//1048576,
                     cpu_ms=round((end.user+end.system-t.user-t.system)*1000),usage=server.usage)),flush=True)
    finally:
        server.close()
