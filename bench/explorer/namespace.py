"""Verify the shell handoff filter against a disposable physical folder in an MTA."""
from pathlib import Path
import sys
from time import sleep
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from check import fixture, explorer

import comtypes
from comtypes.client import CreateObject
import desk_windows


def check():
    comtypes.CoInitializeEx(0)
    try:
        # Resolve the virtual namespace without opening it or enumerating its contents.
        shell = CreateObject('Shell.Application', dynamic=True)
        fixed = shell.NameSpace(17).Self.Path
        assert fixed.casefold() == desk_windows.APPS['File Explorer'][1].casefold()
        with fixture() as (folder, files, state), explorer(folder, state) as scope:
            window, _, validate = scope
            validate()
            assert not desk_windows.explorer_home(window)
            # Exercise positive binding on generated data only. No UI input.
            with patch.dict(desk_windows.APPS, {'File Explorer': ('explorer.exe', str(folder))}):
                for _ in range(25):
                    validate()
                    if desk_windows.explorer_home(window):
                        break
                    sleep(.08)
                else:
                    raise RuntimeError('Shell folder identity unavailable')
            validate()
            assert not desk_windows.explorer_home(window)
    finally:
        comtypes.CoUninitialize()


if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(check).result(timeout=15)
    print('Shell identity and negative guard passed')
