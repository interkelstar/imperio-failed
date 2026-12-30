"""Temporary offline instrumentation for the installed Windows desktop host."""
import json
import os
from pathlib import Path
import re
import runpy
import socket
import subprocess
import sys
import tempfile
from time import monotonic, sleep


THIS = Path(__file__).resolve()
CHECK = THIS.parents[2] / 'src/check_desktop_host.py'
LOCAL = ('127.0.0.1', '::1', b'127.0.0.1', b'::1')
PROXY = 'http://127.0.0.1:1'
SERVER = Path('.local/desk-engine/signed/llama-app.exe')
PYTHON = Path('.local/py/python.exe')


def guard(path):
    """Block nonlocal CPython socket operations for this process only."""
    testing = True

    def deny():
        if not testing:
            with path.open('a', encoding='ascii') as out:
                out.write('denied\n')
        raise PermissionError('Network blocked in offline trial')

    def endpoint(address):
        if not isinstance(address, tuple) or not address or address[0] not in LOCAL:
            deny()

    def audit(event, args):
        if event in ('socket.connect', 'socket.bind', 'socket.sendto', 'socket.sendmsg'):
            endpoint(args[1])
        elif event in ('socket.getaddrinfo', 'socket.gethostbyname'):
            if args[0] not in LOCAL:
                deny()
        elif event in ('socket.gethostbyaddr', 'socket.getnameinfo'):
            deny()

    sys.addaudithook(audit)
    # Check before resolution as well. A name passed directly to connect()
    # may otherwise reach native name resolution before the audit event.
    def wrap(method, index):
        def guarded(sock, *args, **kwargs):
            endpoint(args[index])
            return method(sock, *args, **kwargs)
        return guarded

    for method in ('bind', 'connect', 'connect_ex', 'sendto'):
        setattr(socket.socket, method, wrap(getattr(socket.socket, method), -1))

    # Negative controls dispatch audit events directly. They never touch an
    # external socket or resolver, even in the event of a broken hook.
    for event, args in [('socket.connect', (None, ('192.0.2.1', 443))),
                        ('socket.bind', (None, ('0.0.0.0', 0))),
                        ('socket.sendto', (None, ('2001:db8::1', 123))),
                        ('socket.getaddrinfo', ('offline-probe.invalid', 443, 0, 0, 0))]:
        try:
            sys.audit(event, *args)
        except PermissionError:
            continue
        raise RuntimeError('Missing network audit protection')
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        with socket.create_connection(listener.getsockname(), timeout=2), listener.accept()[0]:
            pass
    path.write_text('guarded\n', encoding='ascii')
    testing = False
    return deny


def instrument(role, folder, root, *, subject=None):
    """Keep installed entry modules and arguments. Only wrap the speech interpreter."""
    mark = folder / f'{role}-{os.getpid()}.log'
    deny = guard(mark)
    python, server = root / PYTHON, root / SERVER
    expected = root / 'bin/Imperio.exe' if role == 'host' else python
    if (Path(sys.executable).resolve() != expected or not sys.flags.isolated
            or any(not Path(p).resolve().is_relative_to(root) for p in sys.path)):
        raise RuntimeError('Unexpected Python environment')

    class LocalChild(subprocess.Popen):
        def __init__(self, args, *pos, **kwargs):
            if role != 'host' or not isinstance(args, (list, tuple)) or not args or kwargs.get('shell'):
                deny()
            executable = Path(args[0]).resolve()
            if kwargs.get('executable') or not executable.is_relative_to(root):
                deny()
            if executable == python and list(args[1:]) == [
                    '-B', '-X', 'utf8', str(root / 'src/next_giga.py'), '--desktop']:
                args = [python, '-I', '-B', '-X', 'utf8', THIS, '--worker', folder, root]
            elif executable == server:
                env = kwargs.get('env', {})
                if (args[1:3] != ['serve', '--model']
                        or args.count('--host') != 1 or args[args.index('--host')+1] != '127.0.0.1'
                        or not {'--offline', '--no-agent', '--no-webui'} <= set(args)
                        or any(env.get(k) != PROXY for k in ('ALL_PROXY', 'HTTP_PROXY', 'HTTPS_PROXY'))
                        or env.get('NO_PROXY') != '127.0.0.1' or env.get('HF_HUB_OFFLINE') != '1'):
                    deny()
            else:
                deny()
            super().__init__(args, *pos, **kwargs)
    subprocess.Popen = LocalChild
    if role == 'worker':
        path = root / 'src/next_giga.py'
        sys.argv = [str(path), '--desktop']
        runpy.run_path(str(path), run_name='__main__')
    else:
        if subject is None:
            subject = runpy.run_path(str(CHECK))['subject']
        subject(folder, root, False)


def watch(process, browser, root, folder):
    """Inspect only this trial's process tree. Export counts and booleans only."""
    import psutil
    host = psutil.Process(process.pid)
    workers, children, consoles = set(), set(), set()
    system = Path(os.environ['SystemRoot']).resolve() / 'System32'
    expected = {root / 'bin/Imperio.exe', root / PYTHON, root / SERVER}
    started = monotonic()
    samples = listeners = 0
    saw_switch = saw_bottom = saw_return = False
    while process.poll() is None:
        if monotonic()-started > 210:
            raise TimeoutError('Offline trial timed out')
        try:
            group = [host, *host.children(recursive=True)]
        except psutil.NoSuchProcess:
            break
        samples += 1
        for proc in group:
            try:
                exe = Path(proc.exe()).resolve()
                if exe == system / 'conhost.exe':
                    parent = proc.parent()
                    if not parent or Path(parent.exe()).resolve() not in (root / PYTHON, root / SERVER):
                        raise RuntimeError('Unexpected console owner')
                    consoles.add(proc.pid)
                elif exe not in expected:
                    name = exe.name if exe.parent == system or exe.is_relative_to(root) else 'unknown'
                    raise RuntimeError('Unexpected desktop descendant: '+name)
                if proc != host:
                    children.add(proc)
                if exe == root / PYTHON:
                    workers.add(proc.pid)
                for conn in proc.net_connections('inet'):
                    if any(addr and addr.ip not in LOCAL for addr in (conn.laddr, conn.raddr)):
                        raise RuntimeError('Non-loopback endpoint observed')
                    if exe == root / SERVER and conn.status == psutil.CONN_LISTEN:
                        listeners += 1
            except psutil.NoSuchProcess:
                continue
        caption = browser.title()
        if caption.startswith(browser.names[1]):
            saw_switch = True
            values = re.search(r'· (\d+)/(\d+)', caption)
            if values:
                at, end = map(int, values.groups())
                saw_bottom |= bool(end and at == end)
        if saw_bottom and caption.startswith(browser.names[0]):
            saw_return = True
        sleep(.1)
    code = process.wait(10)
    marks = list(folder.glob('host-*.log')) + list(folder.glob('worker-*.log'))
    guarded = (bool(workers) and (folder / f'host-{process.pid}.log') in marks and
               all((folder / f'worker-{pid}.log') in marks for pid in workers) and
               all(file.read_text('ascii') == 'guarded\n' for file in marks))
    result = dict(exit=code, measurements=samples, loopback_listener_samples=listeners,
                  private_console_hosts=len(consoles),
                  guarded=guarded, speech_processes=len(workers), switched=saw_switch,
                  bottom=saw_bottom, returned=saw_return, children_gone=not any(
                      child.is_running() for child in children))
    print(json.dumps(result), flush=True)
    if code or not (guarded and listeners and saw_switch and saw_bottom and saw_return
                    and result['children_gone']):
        raise RuntimeError('Offline trial did not pass all checks')


def run():
    import pywin32_bootstrap
    import win32api
    import win32event
    from check_desktop_browser import Browser
    from check_desktop_flow import sound
    from next_child import keep_child_local

    root = (Path(os.environ['LOCALAPPDATA']) / 'Programs/Imperio').resolve()
    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    busy = win32api.GetLastError() == 183
    mutex.Close()
    if busy:
        raise RuntimeError('Another input owner is running')
    clips = [sound(words) for words in ('переключись на соседнюю вкладку справа',
                                        'прокрути до самого низа', 'вернись обратно')]
    with tempfile.TemporaryDirectory(prefix='ImperioOffline-') as name, Browser() as browser:
        folder = Path(name)
        (folder/'owner').write_text(str(browser.pid))
        for i, data in enumerate(clips):
            (folder/f'{i}.raw').write_bytes(data)
        env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                   HF_HUB_DISABLE_TELEMETRY='1', HTTP_PROXY=PROXY, HTTPS_PROXY=PROXY,
                   ALL_PROXY=PROXY, NO_PROXY='127.0.0.1,::1')
        for key in ('APPDATA', 'LOCALAPPDATA', 'USERPROFILE', 'HF_HOME', 'TORCH_HOME', 'TMP', 'TEMP'):
            (folder/key).mkdir()
            env[key] = str(folder/key)
        proc = subprocess.Popen([root / 'bin/Imperio.exe', '-I', '-B', '-X', 'utf8', THIS,
                                 '--host', folder, root], cwd=folder, env=env)
        job = None
        try:
            job = keep_child_local(proc)
            watch(proc, browser, root, folder)
        finally:
            if job:
                job.Close()
            if proc.poll() is None:
                proc.terminate()
            proc.wait(10)


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-check']:
        with tempfile.TemporaryDirectory() as name:
            guard(Path(name)/'test.log')
        print('Four simulated rejects and private loopback passed')
    elif len(sys.argv) == 4 and sys.argv[1] in ('--host', '--worker'):
        instrument(sys.argv[1][2:], Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1:] == ['--installed']:
        run()
    else:
        raise SystemExit('Specify --self-check or --installed')
