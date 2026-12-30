"""Disposable Chrome or Edge, blocked web access, no debugging or personal profile."""
from pathlib import Path
import tempfile
import subprocess
import os
import time
from uuid import uuid4

import pywin32_bootstrap
import win32gui
import win32con
from next_child import keep_child_local
from desk_access import Access, Window, owner, user


class Browser:
    def __init__(self, names=('Wind shelter', 'Wildflower guide', 'Station clock'),
                 engine='chrome', force=False, body=None):
        self.test = tempfile.TemporaryDirectory(prefix='ImperioDesktop-', ignore_cleanup_errors=True)
        self.root = Path(self.test.name)
        self.names = names
        self.nonce = uuid4().hex[:8]
        pages = []
        for n, label in enumerate(names):
            p = self.root / f'page{n}.html'
            article = body[n] if body else (
                f'<h1>Reading room {n}</h1><p>First entry</p>'
                '<button onclick="this.textContent=123">Demonstrate</button>'
                '<div style="height:4500px"></div><p>Last entry</p>')
            p.write_text(f"""<!doctype html><meta charset="utf-8"><title>{label}</title>
            <style>body{{font:24px Segoe UI}}</style>{article}
            <script>
            function log(){{document.title='{label} · '+Math.round(scrollY)+'/'+
                (document.documentElement.scrollHeight-innerHeight)}}
            addEventListener('load', log); addEventListener('scroll', log)
            </script>""", encoding='utf8')
            pages.append(p.as_uri())
        browser = (Path(os.environ['ProgramFiles'])/'Google/Chrome/Application/chrome.exe'
                   if engine == 'chrome' else Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe')
        initial = user.GetForegroundWindow()
        self.process = subprocess.Popen([
            browser, '--user-data-dir='+str(self.root/'profile'), '--disable-background-networking',
            '--disable-sync', '--disable-component-update', '--no-first-run', '--no-default-browser-check',
            '--disable-default-apps', '--disable-extensions', '--disable-background-mode', '--disable-quic',
            '--disable-features=Translate,TranslateUI,MediaRouter,DialMediaRouteProvider,OptimizationHints',
            '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:1',
            '--proxy-bypass-list=<-loopback>', '--window-size=980,720',
            *(['--force-renderer-accessibility'] if force else []), *pages
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.job = keep_child_local(self.process)
        self.pid = self.process.pid
        try:
            for _ in range(120):
                choices = []
                def collect(h, _):
                    if (owner(h) == self.pid and win32gui.IsWindowVisible(h)
                            and win32gui.GetClassName(h) == 'Chrome_WidgetWin_1'):
                        choices.append(h)
                win32gui.EnumWindows(collect, None)
                if len(choices) == 1:
                    self.hwnd = choices[0]
                    if user.GetForegroundWindow() == initial:
                        try:
                            Access().api.ElementFromHandle(self.hwnd).SetFocus()
                        except Exception:
                            pass
                    if (user.GetForegroundWindow() == self.hwnd and
                            any(win32gui.GetWindowText(self.hwnd).startswith(n) for n in names)):
                        self.window = Window.active()
                        time.sleep(.25)
                        return
                time.sleep(.06)
            raise RuntimeError('No isolated browser')
        except BaseException:
            self.close()
            raise

    def title(self):
        if owner(self.hwnd) != self.pid:
            raise RuntimeError('Test window lost')
        return win32gui.GetWindowText(self.hwnd)

    def close(self):
        if hasattr(self, 'hwnd') and owner(self.hwnd) == self.pid:
            win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)
            try:
                self.process.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                pass
        self.job.Close()
        self.process.wait(timeout=5)
        self.test.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


if __name__ == '__main__':
    import sys
    with Browser(engine='edge' if '--edge' in sys.argv else 'chrome', force='--force' in sys.argv) as b:
        a = Access()
        for _ in range(4):
            t = time.monotonic()
            s = a.snapshot(b.window)
            print(round(1000*(s.captured-t)), 'ms', s.title, len(s.items), len(s.tabs), len(s.body), s.private)
            time.sleep(.15)
        for x in s.items:
            if x.role in ('Document', 'TabItem') or x.scroll >= 0 or x in s.body[:8]:
                print(x)
