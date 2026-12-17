"""Diagnostic only. Shorten synthetic trailing silence without changing cached clips."""
import transfer_check as test
from residency import pool

def earlier_release(pcm):
    end=max(j+len(pcm[j:j+640]) for j in range(0,len(pcm),640)
            if test.audioop.rms(pcm[j:j+640],2)>100)
    return pcm[:end+2560]

if __name__=='__main__':
    test.app=test.QApplication([])
    test.app.setQuitOnLastWindowClosed(False)
    test.panel=test.Panel(test.app,True)
    test.panel.modes.actions()[0].setChecked(True)
    test.models={lang:test.Model(lang) for lang in ('ru','en')}
    pool.prime()
    for i in (2,7,7,2):
        test.trial(i,earlier_release(test.audio(*test.cases[i][1:3])))
        test.time.sleep(.4)
    test.app.quit()
