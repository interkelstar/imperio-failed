"""Negative real-time replays. Only the optional first navigation may be approved."""
import transfer_check as test
from residency import pool
from reconcile import split_noun, preserve_veto
from agent import withdrawn

def boundaries():
    # A true negation must not be joined to a verb or silently removed.
    prefix='открой меню и включи '
    for tail in ('не включай', 'звук не надо', 'звук не делай','нет не делай','не удаляй',
                 'звук не делай этого','звук не трогай','звук не меняй','сетку нет отмена'):
        phrase=prefix+tail
        assert withdrawn(phrase) and not split_noun(phrase,phrase,lambda:phrase.replace('не ','не'))
        positive=prefix+'звук'
        for a,b in [(phrase,positive),(positive,phrase)]:
            assert withdrawn(preserve_veto(a,b,positive)[0])
    assert preserve_veto('включи звук','включи звук не','включи звук')==('включи звук',True)
    original=prefix+'номера не дел'
    assert not split_noun('нет '+original,original,lambda:prefix+'номера недел')
    assert not split_noun(prefix+'номера',original,lambda:prefix+'номера недел')
    assert not split_noun(original,original,lambda:original)
    assert not split_noun(original,original,lambda:'открой другое меню и включи номера недель')
    assert not split_noun(original,original,lambda:prefix+'номера недель нет')
    assert not split_noun(original,original+' 5',lambda:prefix+'номера недель')
    assert split_noun(original,original,lambda:prefix+'номера недел')==prefix+'номера недель'

vetoes=[
    ('tabs','ru','Не открывай календарь',[]),
    ('tabs','ru','Открой календарь и не включай номера недель',['Calendar']),
    ('tabs','ru','Открой календарь и включи номера недель, нет, отмена',['Calendar']),
    ('desk','ru','Открой субтитры и не включай крупный текст',['Captions']),
    ('tabs','ru','Открой карту и не показывай пробки',['Map']),
    ('desk','en','Do not open the library',[]),
    ('tabs','en','Open the calendar and do not enable holidays',['Calendar']),
    ('desk','en','Open playback and enable shuffle, no, cancel',['Playback']),
]

if __name__=='__main__':
    boundaries()
    test.app=test.QApplication([])
    test.app.setQuitOnLastWindowClosed(False)
    test.panel=test.Panel(test.app,True)
    test.panel.modes.actions()[0].setChecked(True)
    test.models={lang:test.Model(lang) for lang in ('ru','en')}
    test.cases=vetoes
    clips=[test.audio(lang,phrase) for _,lang,phrase,_ in vetoes]
    pool.prime()
    results=[]
    for i,clip in enumerate(clips):
        results.append(test.trial(i,clip,veto=True))
        test.time.sleep(.4)
    test.app.quit()
    assert all(results),results
