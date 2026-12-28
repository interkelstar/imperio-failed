"""Read only benchmark-owned inference process counters."""
from contextlib import contextmanager
from threading import Event, Thread
from time import perf_counter_ns

from abi import require


def now():
    return perf_counter_ns()/1e6


@contextmanager
def observe(pid, port=None, *, emit):
    """Observe only our runtime's PID. Never publish endpoint addresses or unrelated counters."""
    import psutil
    import pywin32_bootstrap
    import win32pdh as pdh

    process = psutil.Process(pid)
    stop = Event()
    data = dict(samples=0, peak_engine_pct=0., peak_rss_mib=0, unexpected_tcp=0, pdh_errors=0)
    cpu = process.cpu_times()
    start = now()
    errors = []

    def watch():
        query = None
        counters = []
        try:
            try:
                query = pdh.OpenQuery()
                _, names = pdh.EnumObjectItems(None, None, 'GPU Engine', pdh.PERF_DETAIL_WIZARD)
                counters = [pdh.AddCounter(query, rf'\GPU Engine({name})\Utilization Percentage')
                            for name in set(names) if name.startswith(f'pid_{pid}_')
                            and ('Compute' in name or '3D' in name)]
                if counters:
                    pdh.CollectQueryData(query)
            except pdh.error:
                data['pdh_errors'] += 1
                counters = []
            while not stop.is_set():
                data['samples'] += 1
                data['peak_rss_mib'] = max(data['peak_rss_mib'], process.memory_info().rss//1048576)
                for c in process.net_connections('tcp'):
                    if (port is None or tuple(c.laddr) != ('127.0.0.1', port) or
                            c.raddr and c.raddr.ip != '127.0.0.1'):
                        data['unexpected_tcp'] += 1
                if counters:
                    try:
                        pdh.CollectQueryData(query)
                        for counter in counters:
                            value = pdh.GetFormattedCounterValue(counter, pdh.PDH_FMT_DOUBLE)[1]
                            data['peak_engine_pct'] = max(data['peak_engine_pct'], round(value, 3))
                    except (pdh.error, pdh.counter_status_error):
                        data['pdh_errors'] += 1
                stop.wait(.15)
        except Exception as exc:
            errors.append(type(exc).__name__)
        finally:
            if query is not None:
                pdh.CloseQuery(query)

    sampler = Thread(target=watch, name='Synthetic process counters')
    sampler.start()
    try:
        yield
    finally:
        stop.set()
        sampler.join()
        after = process.cpu_times()
        emit(group='placement', runtime='dll' if port is None else 'http', errors=errors,
             elapsed_ms=round(now()-start), cpu_ms=round(
                 1000*(after.user+after.system-cpu.user-cpu.system)), **data)
    require(not errors and not data['unexpected_tcp'], 'Monitor failure or unexpected TCP')
    require(data['peak_engine_pct'] > 0, 'No process GPU evidence')
