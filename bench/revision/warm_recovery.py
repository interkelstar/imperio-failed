"""Stop only our own Vulkan helper during public prefill. No audio or UI."""
from pathlib import Path
import sys
from threading import Timer
from time import perf_counter as clock

import psutil
import desk_engine
from desk_intent import PRIME, visit_goal


class InterruptPrefill(desk_engine.Engine):
    victim = None

    def _post(self, method, path, body=None, timeout=5):
        if (self.victim is not None or self.backend != 'vulkan' or path != '/completion'
                or body['id_slot'] != 3):
            return super()._post(method, path, body, timeout)
        child = self.proc
        assert child.poll() is None
        process = psutil.Process(child.pid)
        assert process.ppid() == psutil.Process().pid
        assert Path(process.exe()).samefile(desk_engine.SERVER)
        assert process.cmdline()[1:3]==['serve','--model']
        self.victim = child
        interrupt = Timer(.06, child.terminate)
        interrupt.start()
        try:
            return super()._post(method, path, body, timeout)
        finally:
            interrupt.join()


def main():
    root = Path(sys.executable).resolve().parents[2]
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    assert Path(desk_engine.__file__).resolve().parent == root/'src'
    assert not any(p.info['name'].lower() in {'imperio.exe','llama-server.exe','llama-app.exe'}
                   for p in psutil.process_iter(['name']) if p.info['name'])
    t = clock()
    with InterruptPrefill(cancelled=lambda: False) as engine:
        engine.prime(PRIME)
        assert engine.backend == 'cpu' and engine.victim.poll() is not None
        assert engine.victim != engine.proc and engine.proc.poll() is None
        assert len(engine._checks)==12 and engine._policy and not engine._used
        ready = clock()-t
        response = visit_goal(engine, 'Открой соседнюю вкладку и спустись в конец документа.', lambda: True)
        assert response in ('answer','edge','page','partial','none') and engine._used=={3}
        engine.forget()
        assert not engine._screen and not engine._used and engine.proc.poll() is None
        print(root, 'backend', engine.backend, 'ready_s', round(ready,2), 'reply', response)
    assert engine.proc.poll() is not None
    print('Both children exited, total_s', round(clock()-t,2))


if __name__ == '__main__':
    main()
