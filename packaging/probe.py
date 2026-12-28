"""Disposable installation smoke check. No models, GUI windows or audio streams."""
import os
from pathlib import Path
import subprocess
import sys


def inside():
    import site
    import threading
    app = Path(__file__).resolve().parents[1]
    assert Path(sys.executable).resolve() == app / 'bin/Imperio.exe'
    assert Path.cwd() == app and sys.flags.isolated and site.ENABLE_USER_SITE is False
    assert sys.dont_write_bytecode and all(Path(p).resolve().is_relative_to(app) for p in sys.path)
    import pywin32_bootstrap
    import win32gui, win32api, win32con, win32job
    import psutil, comtypes, _sounddevice
    for package in (psutil, comtypes):
        assert Path(package.__file__).resolve().is_relative_to(app / '.local/support')
    from PySide6 import QtCore, QtGui, QtWidgets
    from next_uia import U
    assert U.UIA_NamePropertyId and 'win32ui' not in sys.modules
    assert (app / '.local/py/PySide6/plugins/imageformats/qico.dll').is_file()
    # Explorer's bare launch executes the desktop as part of Python startup.
    # Check that a new Python thread can import native libraries at this point.
    loaded = threading.Event()

    def imports():
        import tokenizers, numpy, onnxruntime
        loaded.set()

    worker = threading.Thread(target=imports)
    worker.start()
    worker.join(15)
    assert loaded.is_set()
    (app.parent / 'probe-ok.txt').write_text(repr(sys.argv[1:]), encoding='utf-8')
    return 32


def exercise(app):
    profile = app.parent / 'mock-profile'
    user_site = profile / 'Python/Python312/site-packages'
    user_site.mkdir(exist_ok=True, parents=True)
    (user_site / 'probe.pth').write_text(str(profile), encoding='utf-8')
    env = dict(os.environ, APPDATA=str(profile), PYTHONPATH=str(profile), PYTHONHOME=str(profile),
               HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', TRANSFORMERS_OFFLINE='1')
    status = app.parent / 'probe-ok.txt'
    for args, code in (([], 0), (['-I', '-B', '-X', 'utf8', app / 'src/imperio_desktop.py',
                                  '--background', 'Проверка'], 32)):
        status.write_text('', encoding='utf-8')
        result = subprocess.run([app / 'bin/Imperio.exe', *args], env=env, cwd=app.parent,
                                timeout=35, creationflags=subprocess.CREATE_NO_WINDOW)
        recorded = status.read_text(encoding='utf-8')
        assert result.returncode == code and recorded == repr(args[5:]), (result, recorded)
        print('Windowed host ok', code, flush=True)
    # Import the worker's actual dependencies. Do not initialize a decoder.
    code = ('import sys; from next_giga import ASSETS, LOCAL; '
            'sys.path[:0] = [str(ASSETS/"packages"), str(LOCAL/"lab"), str(ASSETS)]; '
            'from modeling_gigaam import GigaAMDualASR, GigaAMStreaming; '
            'import safetensors.torch; print("Speech imports ok")')
    subprocess.run([app / '.local/py/python.exe', '-B', '-X', 'utf8', '-c', code],
                   env=env, cwd=app.parent, check=True, timeout=60)
    assert not list(app.rglob('*.pyc'))


if __name__ == '__main__':
    if Path(__file__).name == 'imperio_desktop.py':
        try:
            raise SystemExit(inside())
        except Exception:
            import traceback
            (Path(__file__).resolve().parents[2] / 'probe-ok.txt').write_text(
                traceback.format_exc(), encoding='utf-8')
            raise SystemExit(1)
    exercise(Path(sys.argv[1]).resolve())
