"""Offline regression and replay. No microphone, actual Downloads or launches."""
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from imperio import Panel, QApplication, Model, parse, actions, user
from speech import Decoder, ROOT
import audioop
from piper import PiperVoice

def wait(condition, limit=12):
    until=time.monotonic()+limit
    while not condition():
        assert time.monotonic()<until, 'timeout'
        app.processEvents()
        time.sleep(.002)

def speak(s):
    data = b''.join(x.audio_int16_bytes for x in voice.synthesize(s))
    return audioop.ratecv(data,2,1,22050,16000,None)[0]

def now():
    return time.perf_counter()*1000

def test():
    for s in ('delete downloads','не открой калькулятор','open downloads and calculator',
              'open downloads [unk]','открой загрузки отмена','нет второй',''):
        assert not parse(s), s
    assert parse('нет второй',True)=='pdf2'
    assert parse('open downloads latest pdf no the second pdf')=='pdf2'
    assert parse('otwórz pobrane')=='downloads'
    assert parse('открой второй пэ дэ эф нет последний')=='pdf1'
    for i,name in enumerate(('older.pdf','newest.pdf','notes.txt','fake.pdf.exe')):
        f=folder/name
        f.write_bytes(b'%PDF')
        actions.os.utime(f,(1000+i,1000+i))
    assert [r[2].name for r in actions.files(folder,True)]==['newest.pdf','older.pdf']
    panel.probe()
    for key in (119,134):
        panel.key(key,True)
        panel.key(key,False)
        assert not panel.session and 'up' in panel.text.text()
    panel.clear()
    start=now()
    panel.model=Model('ru')
    print('model ms',round(now()-start))
    cases = [('открой загрузки','downloads'),('открой настройки блютуз','bluetooth'),
             ('открой калькулятор','calculator'),('открой блокнот','notepad'),
             ('открой проводник','explorer'),('открой последний пэ дэ эф','pdf1'),
             ('открой загрузки и покажи последний пэ дэ эф, нет, второй','pdf2')]
    for phrase,intent in cases:
        pcm=speak(phrase)
        d=Decoder(panel.model)
        first=None
        for i in range(0,len(pcm),1280):
            if d.feed(pcm[i:i+1280]) and first is None:
                first=i//32+40
        text=d.feed(None)
        print(intent,first,text)
        assert parse(text)==intent
    start=now()
    focus=user.GetForegroundWindow()
    panel.begin(pcm)
    app.processEvents()
    panel.repaint()
    print('show ms',round(now()-start))
    assert user.GetForegroundWindow()==focus
    wait(lambda:panel.transcript)
    print('partial ms',round(now()-start))
    wait(lambda:panel.preview)
    launch.assert_called_once_with('downloads')
    launch.reset_mock()
    print('preview ms',round(now()-start),'of',len(pcm)//32)
    assert not panel.final
    wait(lambda:panel.final)
    print('final ms',round(now()-start))
    wait(lambda:panel.pending)
    assert panel.pending[1][2].name=='older.pdf'
    assert not launch.called and not opened.called
    panel.grab().save(str(ROOT/'.local/preview.png'))
    (folder/'new.pdf').write_bytes(b'%PDF')
    panel.open_pdf()
    assert not opened.called
    (folder/'new.pdf').unlink()
    panel.begin(speak('открой последний пэ дэ эф'))
    wait(lambda:panel.pending)
    assert panel.pending[0]==0
    panel.begin(speak('нет второй'))
    wait(lambda:panel.pending)
    assert panel.pending[0]==1
    panel.confirm.click()
    opened.assert_called_once_with(folder/'older.pdf')
    panel.begin(pcm)
    old=panel.session
    wait(lambda:panel.transcript)
    start=now()
    panel.key(27,True)
    panel.words(old,'открой калькулятор',True)
    assert old.cancel.is_set() and not panel.isVisible() and not launch.called
    print('cancel UI ms',round(now()-start,2))
    panel.begin(speak('открой калькулятор'))
    wait(lambda:launch.called)
    launch.assert_called_once_with('calculator')
    panel.begin(bytes(16000))
    wait(lambda:panel.final)
    assert launch.call_count==1
    panel.free.setChecked(True)
    panel.begin(speak('открой калькулятор'))
    wait(lambda:panel.final)
    assert 'Transcript only' in panel.status.text() and launch.call_count==1
    print('PASS')

if __name__=='__main__':
    app=QApplication([])
    app.setQuitOnLastWindowClosed(False)
    panel=Panel(app,True)
    voice=PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    with tempfile.TemporaryDirectory() as temp, patch.object(actions,'dispatch') as launch, patch.object(actions.os,'startfile') as opened:
        folder=Path(temp)
        with patch.object(actions,'downloads',return_value=folder):
            test()
