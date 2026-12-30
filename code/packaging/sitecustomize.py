"""Startup of the application-private, windowed CPython distribution only."""
import sys

sys.dont_write_bytecode = True


def _start():
    import os
    import site
    from pathlib import Path

    root = Path(sys.executable).resolve().parents[1]
    if Path(sys.executable).resolve() != root / 'bin' / 'Imperio.exe':
        return
    if (not sys.flags.isolated or site.ENABLE_USER_SITE is not False
            or any(not Path(p).resolve().is_relative_to(root) for p in sys.path)):
        raise RuntimeError('Invalid application search path')
    os.chdir(root)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'SD_ENABLE_ASIO',
                'QT_QPA_PLATFORM', 'QT_STYLE_OVERRIDE'):
        os.environ.pop(key, None)
    plugins = root / '.local/py/PySide6/plugins'
    os.environ['QT_PLUGIN_PATH'] = str(plugins)
    os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = str(plugins / 'platforms')
    os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TRANSFORMERS_OFFLINE='1', FLM_DISABLE_UPDATE_CHECK='1')
    if sys.argv != ['']:
        return  # The Start menu and login shortcut pass the script explicitly.

    # A direct Explorer launch has no script argument. Use the same entry
    # point, then let Python complete ordinary shutdown and atexit cleanup.
    import runpy
    try:
        runpy.run_path(str(root / 'src/imperio_desktop.py'), run_name='__main__')
    except SystemExit:
        pass


try:
    _start()
except Exception:
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, 'Не удалось запустить Imperio. Переустановите приложение.',
                                    'Imperio', 0x10)
    raise SystemExit(1)
