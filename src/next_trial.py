"""Prevent a synthetic trial from sharing the foreground with another owner."""
from contextlib import contextmanager


@contextmanager
def trial_owner():
    import pywin32_bootstrap
    import win32api
    import win32event

    mutex = win32event.CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183:
            raise RuntimeError('Another Imperio instance owns the input')
        yield
    finally:
        mutex.Close()
