"""Replay a synthetic command through the live controller and real Explorer."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from threading import Thread
import time
import audioop
import pywin32_bootstrap
import win32com.client
from piper import PiperVoice
from imperio import Panel, QApplication, Model, actions, F8
from speech import ROOT

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
panel = Panel(app,True)
panel.model = Model('ru')
voice = PiperVoice.load(str(ROOT/'.local/voice.onnx'))
phrase = 'открой загрузки и покажи последний пэ дэ эф, нет, второй'
data = b''.join(x.audio_int16_bytes for x in voice.synthesize(phrase))
pcm = audioop.ratecv(data,2,1,22050,16000,None)[0]

class Replay:
    def __init__(self,**kwargs):
        self.callback = kwargs['callback']
    def start(self):
        def replay():
            for i in range(0,len(pcm),1280):
                time.sleep(max(0,start+(i+1280)/32000-time.perf_counter()))
                if not panel.session or panel.session.stop.is_set():
                    break
                self.callback(pcm[i:i+1280],640,None,False)
        self.thread = Thread(target=replay)
        self.thread.start()
    def abort(self):
        self.thread.join()
    def close(self):
        pass

with TemporaryDirectory(prefix='ImperioDemo') as name:
    folder=Path(name)
    for i,filename in enumerate(('Previous.pdf','Latest.pdf')):
        path=folder/filename
        path.write_bytes(b'%PDF')
        actions.os.utime(path,(10000+i,10000+i))
    with patch.object(actions,'downloads',return_value=folder), patch('audio.sd.RawInputStream',Replay):
        start=time.perf_counter()
        def step(test,label):
            while not test():
                app.processEvents()
                time.sleep(.002)
                if time.perf_counter()-start>12:
                    raise RuntimeError(label+' timeout: '+panel.status.text())
            print(label, round((time.perf_counter()-start)*1000))
        try:
            panel.key(F8,True)
            step(lambda:panel.isVisible(),'overlay')
            step(lambda:panel.transcript,'partial')
            step(lambda:panel.preview,'sorted')
            step(lambda:actions.folder_visible(folder),'Explorer verified')
            assert time.perf_counter()-start < len(pcm)/32000
            step(lambda:time.perf_counter()-start>=len(pcm)/32000+.06,'release')
            panel.key(F8,False)
            step(lambda:panel.pending,'confirmation')
            assert panel.pending[1][2].name=='Previous.pdf'
            step(lambda:time.perf_counter()-start>len(pcm)/32000+2,'dismiss')
            panel.key(27,True)
            assert not panel.isVisible()
            print('PASS')
        finally:
            panel.clear()
            for window in win32com.client.Dispatch('Shell.Application').Windows():
                if Path(window.Document.Folder.Self.Path)==folder:
                    window.Quit()
                    break
