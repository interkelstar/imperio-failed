"""Run transfer replay off the input desktop, using fixture-thread activation only."""
import os
import subprocess
import sys
import uuid
from pathlib import Path
import pywin32_bootstrap
import win32process as wp
import win32service as ws
import win32event

def launch(ids):
    name='ImperioLab'+uuid.uuid4().hex
    # Create a private desktop for the lifetime of the test. Never switch desktops.
    desk=ws.CreateDesktop(name,0,0xF01FF,None)
    si=wp.STARTUPINFO()
    si.lpDesktop=name
    cmd=subprocess.list2cmdline([sys.executable,'-X','utf8',__file__,'worker',name,*ids])
    proc,thread,pid,tid=wp.CreateProcess(None,cmd,None,None,False,subprocess.CREATE_NO_WINDOW,None,None,si)
    win32event.WaitForSingleObject(proc,-1)
    log=Path('.local')/(name+'.log')
    print(log.read_text(encoding='utf8'),end='')
    return wp.GetExitCodeProcess(proc)

def replay(name,ids):
    import ctypes as c
    import traceback
    from unittest.mock import patch
    import win32gui as gui
    u=c.windll.user32
    u.GetThreadDesktop.restype=c.c_void_p
    desktop=u.GetThreadDesktop(c.windll.kernel32.GetCurrentThreadId())
    buf=c.create_unicode_buffer(128)
    assert u.GetUserObjectInformationW(c.c_void_p(desktop),2,buf,c.sizeof(buf),None)
    assert buf.value==name and name.startswith('ImperioLab') and not gui.GetForegroundWindow()
    with (Path('.local')/(name+'.log')).open('w',encoding='utf8') as output:
        sys.stdout=output
        try:
            import transfer_check as test
            import imperio,focus
            from residency import pool
            real=gui.GetForegroundWindow
            class Scope:
                tid=None
                def GetForegroundWindow(self):
                    if real():
                        raise RuntimeError('Test desktop became interactive')
                    if not self.tid:
                        def find(h,_):
                            tid,pid=wp.GetWindowThreadProcessId(h)
                            if gui.IsWindowVisible(h) and pid!=os.getpid() and active(tid)==h:
                                self.tid=tid
                            return True
                        gui.EnumWindows(find,None)
                    return active(self.tid) if self.tid else 0
                def __getattr__(self,key):
                    return getattr(u,key)
            def active(tid):
                # GUITHREADINFO on x64. No focus, text or input data from the user desktop.
                info=(c.c_uint64*9)()
                info[0]=c.sizeof(info)
                return info[1] if u.GetGUIThreadInfo(tid,c.byref(info)) else 0
            test.app=imperio.QApplication([])
            test.app.setQuitOnLastWindowClosed(False)
            test.panel=imperio.Panel(test.app,True)
            test.panel.modes.actions()[0].setChecked(True)
            test.models={lang:imperio.Model(lang) for lang in ('ru','en')}
            pool.prime()
            for i in ids:
                scope=Scope()
                with patch.object(gui,'GetForegroundWindow',scope.GetForegroundWindow), patch.object(
                        focus,'user',scope), patch.object(imperio,'user',scope):
                    test.trial(i,test.audio(*test.cases[i][1:3]))
                test.time.sleep(.4)
            test.app.quit()
            pool.release()
        except BaseException:
            traceback.print_exc(file=output)
            return 1
        finally:
            sys.stdout=sys.__stdout__
    return 0

if __name__=='__main__':
    if sys.argv[1:2]==['worker']:
        sys.exit(replay(sys.argv[2],list(map(int,sys.argv[3:]))))
    sys.exit(launch(sys.argv[1:] or list(map(str,range(16)))))
