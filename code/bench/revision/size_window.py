"""Real Win32 frame, scripted decisions and independent before/after geometry."""
import argparse
from ctypes import windll, c_void_p
from ctypes import wintypes as w
from pathlib import Path
from queue import Queue
import sys
from threading import Thread
from time import monotonic, sleep

sys.path.insert(0,str(Path(__file__).parent))
try:
    from expand_window import TITLE, owned, require, emit, module_hashes, runtime_root
finally:
    sys.path.pop(0)


def exercise(token, window, focused, observe):
    from desk_actions import Action
    from desk_session import Session, Speech
    from desk_access import Refused
    import win32gui

    faults, notices = [], []

    def report(event, value):
        if event == 'sent':
            notices.append(value)
            if case == 'withdraw':
                session.speech = Speech(999,'Отмена',True)
        if event == 'fault':
            faults.append(event)

    def geometry():
        require(focused(), 'Lost foreground')
        rect = tuple(win32gui.GetWindowRect(window.hwnd))
        expanded = bool(windll.user32.IsZoomed(w.HWND(window.hwnd)))
        require(focused() and not win32gui.IsIconic(window.hwnd), 'Frame unavailable')
        return rect, expanded

    session = Session(window,None,None,report=report)
    request = None
    observer = Thread(target=session._observe,daemon=True)
    try:
        require(observe()==(False,[]),'Unexpected state')
        original = geometry()
        require(not original[1], 'Initial state not normal')
        observer.start()
        previous = None
        for n, case in enumerate(('decline','withdraw','maximize','decline-restore','restore')):
            start=monotonic()
            while monotonic()-start<3:
                require(focused() and observer.is_alive() and not session.done.is_set(),'Lost scope')
                before=session.scene
                if before and before.captured>start:
                    break
                sleep(.01)
            else:
                raise RuntimeError('No fresh scene')
            require(before.window==window and before.title==TITLE+token and not before.private
                    and not before.incomplete,'Wrong observation')
            prior=geometry()
            restoring=n>=3
            require(prior[1]==restoring,'Unexpected size')
            op='restore' if restoring else 'maximize'
            action=Action(op,window=window)
            bound=session.speech=Speech(n+1,'Размер окна',True)
            attempts=session.sent
            notices.clear()
            outcomes=Queue()

            def current():
                return focused() and not session.done.is_set() and bound.same_input(session.speech)

            def send():
                try:
                    outcomes.put(('ok',session._dispatch(action,before,current)))
                except InterruptedError:
                    outcomes.put(('interrupted',None))
                except Refused as exc:
                    outcomes.put(('denied' if str(exc)=='Действие отменено' else 'refused',None))
                except Exception as exc:
                    outcomes.put((type(exc).__name__,None))

            request=Thread(target=send,daemon=True)
            request.start()
            while request.is_alive() and not session.prompt and monotonic()-start<5:
                require(current(),'Stale request')
                sleep(.01)
            prompt=session.prompt
            if not prompt:
                emit(case=case, stage='review', faults=faults)
                raise RuntimeError('No approval offered')
            label='Вернуть обычный размер этого окна' if restoring else 'Развернуть только это окно'
            require(prompt[:2]==(window.app,label) and current(),'Wrong review')
            if previous:
                previous(True)
            sleep(.25)
            require(session.prompt is prompt and current() and not notices and geometry()==prior
                    and session.sent==attempts,'Unapproved effect')
            previous=prompt[2]
            previous(not case.startswith('decline'))
            request.join(7)
            require(not request.is_alive() and not outcomes.empty(),'No retirement')
            reason,result=outcomes.get_nowait()
            success=case in ('maximize','restore')
            want='ok' if success else 'interrupted' if case=='withdraw' else 'denied'
            sleep(.18)
            after=geometry()
            verified=bool(result and result.changed and result.verified and result.scene.window==window)
            expected=not restoring if success else restoring
            ok=(reason==want and success==verified and not faults
                and session.sent-attempts==int(success) and session.prompt is None
                and notices==([op] if success or case=='withdraw' else [])
                and after[1]==expected and (after[0]!=prior[0])==success
                and (expected or after==original) and observe()==(False,[]))
            emit(case=case, ok=ok, outcome=reason, changed=prior!=after, verified=verified,
                 attempts=session.sent-attempts, notices=notices)
            require(ok,'Frame verdict disagrees')
    finally:
        session.cancel()
        for worker in (observer,request):
            if worker and worker.ident:
                worker.join(3)
                require(not worker.is_alive(),'Worker still active')
        session.discard()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', required=True)
    parser.add_argument('--installed', action='store_true')
    args = parser.parse_args()
    root = runtime_root(args.installed)
    windll.user32.SetProcessDpiAwarenessContext(c_void_p(-4))
    hashes = module_hashes(root)
    import win32api, win32event
    owner=win32event.CreateMutex(None,False,r'Local\ImperioVoice_1')
    try:
        require(win32api.GetLastError()!=183,'Another owner')
        emit(installed=args.installed, scripted=True, hashes=hashes)
        with owned() as frame:
            exercise(*frame)
    finally:
        owner.Close()
    emit(completed=True)


if __name__=='__main__':
    main()
