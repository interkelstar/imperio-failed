"""Run an inert Win32 control on a new non-input desktop. No desktop switching."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import traceback
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve()
USER = c.WinDLL('user32', use_last_error=True)
KERNEL = c.WinDLL('kernel32', use_last_error=True)
USER.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
USER.CreateDesktopW.restype = w.HANDLE
USER.GetThreadDesktop.argtypes = [w.DWORD]
USER.GetThreadDesktop.restype = w.HANDLE
USER.CloseDesktop.argtypes = [w.HANDLE]
USER.OpenInputDesktop.argtypes = [w.DWORD, w.BOOL, w.DWORD]
USER.OpenInputDesktop.restype = w.HANDLE
USER.GetUserObjectInformationW.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
READ_OBJECTS, CREATE_WINDOW, WRITE_OBJECTS = 1, 2, 128


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def name(desktop):
    buf, needed = c.create_unicode_buffer(256), w.DWORD()
    require(desktop and USER.GetUserObjectInformationW(desktop, 2, buf, c.sizeof(buf),
                                                       c.byref(needed)), 'No desktop name')
    return buf.value


def own_desktop():
    return name(USER.GetThreadDesktop(KERNEL.GetCurrentThreadId()))


def input_is_default():
    desktop = USER.OpenInputDesktop(0, False, READ_OBJECTS)
    if not desktop:
        return False
    try:
        return name(desktop).casefold() == 'default'
    finally:
        require(USER.CloseDesktop(desktop), 'Input reference did not close')


TOOLS = dict(tree='expand_window', size='size_window', card='confirmation_live')


def inner(args):
    trial = args.inner
    require(trial.startswith('ImperioLab_') and len(trial) == 43
            and all(k in '0123456789abcdef' for k in trial[11:]), 'Bad trial')
    folder = Path.cwd()
    require(folder.resolve().parent == ROOT/'.local' and folder.name.startswith('separate-'),
            'Wrong journal path')
    with (folder/'trial.txt').open('x', encoding='utf8', buffering=1) as stream:
        with redirect_stdout(stream), redirect_stderr(stream):
            try:
                require(own_desktop() == trial and input_is_default(), 'Wrong test desktop')
                print('Isolated non-input desktop')
                os.environ['IMPERIO_FIXTURE_DESKTOP'] = trial
                script = HERE.with_name(TOOLS[args.test]+'.py')
                sys.argv = [str(script), '--live']
                if args.installed:
                    sys.argv.append('--installed')
                runpy.run_path(str(script), run_name='__main__')
                require(own_desktop() == trial and input_is_default(), 'Desktop changed')
            except Exception:
                traceback.print_exc()
                return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', required=True)
    parser.add_argument('--test', choices=TOOLS, required=True)
    parser.add_argument('--installed', action='store_true')
    parser.add_argument('--inner', help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode, 'Use -I -B -X utf8')
    if args.inner:
        return inner(args)

    import pywin32_bootstrap
    import win32process as process
    import win32event
    import win32con as wc
    import win32api
    from next_child import keep_child_local

    base = Path(os.environ['LOCALAPPDATA'])/'Programs/Imperio' if args.installed else ROOT
    exe = base/'.local/py/python.exe'
    require(exe.resolve() == exe and Path(sys.executable).resolve() == exe, 'Wrong executable')
    require(own_desktop().casefold() == 'default' and input_is_default(), 'No active test session')
    folder = Path(tempfile.mkdtemp(dir=ROOT/'.local', prefix='separate-'))
    print(folder)
    trial = 'ImperioLab_'+os.urandom(16).hex()
    # Default security, no inherited handles, no switch right, no global hooks.
    desktop = USER.CreateDesktopW(trial, None, None, 0, READ_OBJECTS|CREATE_WINDOW|WRITE_OBJECTS, None)
    if not desktop:
        raise c.WinError(c.get_last_error())
    owner = child = thread = None
    try:
        require(name(desktop) == trial and input_is_default(), 'Desktop mismatch')
        info = process.STARTUPINFO()
        info.lpDesktop = trial
        cmd = [str(exe), '-I', '-B', '-X', 'utf8', '-u', str(HERE),
               '--live', '--test', args.test, '--inner', trial]
        if args.installed:
            cmd.append('--installed')
        child, thread, pid, _ = process.CreateProcess(str(exe), subprocess.list2cmdline(cmd),
            None, None, False, wc.CREATE_NO_WINDOW|wc.CREATE_SUSPENDED, None, str(folder), info)
        owner = keep_child_local(SimpleNamespace(pid=pid))
        require(process.ResumeThread(thread) == 1, 'Unexpected suspension')
        require(win32event.WaitForSingleObject(child, 90000) == wc.WAIT_OBJECT_0, 'Fixture timeout')
        code = process.GetExitCodeProcess(child)
        if (folder/'trial.txt').is_file():
            print((folder/'trial.txt').read_text(encoding='utf8'))
        require(input_is_default(), 'Desktop changed')
        return code
    finally:
        if owner:
            owner.Close()
        if child:
            if win32event.WaitForSingleObject(child, 1000) == wc.WAIT_TIMEOUT:
                win32api.TerminateProcess(child, 1)
                win32event.WaitForSingleObject(child, 3000)
            child.Close()
        if thread:
            thread.Close()
        require(USER.CloseDesktop(desktop), 'Private desktop did not close')


if __name__ == '__main__':
    raise SystemExit(main())
