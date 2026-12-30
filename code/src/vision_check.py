"""Exercise PrintWindow and local image reasoning on a bitmap-only target."""
import subprocess,sys,time,psutil
from perception import View
from local_ai import Engine
from agent import describe

if '--window' in sys.argv:
    from PySide6.QtWidgets import QApplication,QLabel
    from PySide6.QtGui import QPixmap,QPainter,QFont
    app=QApplication([])
    label=QLabel()
    label.setWindowTitle('Preview')
    pix=QPixmap(680,330)
    pix.fill('#ffffff')
    painter=QPainter(pix)
    painter.setFont(QFont('Arial',23))
    lines=(['Harbor    $37','Meadow    $18','Lighthouse    $64'] if '--price' in sys.argv else
           ['Sync failed: E403','Access denied.','Read permission required.'])
    for i,line in enumerate(lines):
        painter.drawText(40,70+i*90,line)
    painter.end()
    label.setPixmap(pix)
    if '--change' in sys.argv:
        from PySide6.QtCore import QTimer
        def replace():
            revised=QPixmap(680,330)
            revised.fill('#ffffff')
            painter=QPainter(revised)
            painter.setFont(QFont('Arial',23))
            for i,line in enumerate(['Harbor    $12','Meadow    $48','Lighthouse    $64']):
                painter.drawText(40,70+i*90,line)
            painter.end()
            label.setPixmap(revised)
        QTimer.singleShot(6100,replace)
    label.show()
    label.activateWindow()
    print(int(label.winId()),flush=True)
    app.exec()
    sys.exit()

engine=Engine(sys.argv[1] if len(sys.argv)>1 else 'qwen3.5:4b')
try:
    results=[]
    print('model pid',engine.proc.pid,flush=True)
    for flag,question in [('--price','Name the cheapest offer and its price.'),('--error','What error code is visible and why did it happen?')]:
        p=subprocess.Popen([sys.executable,'src/vision_check.py','--window',flag],stdout=subprocess.PIPE)
        try:
            v=View(int(p.stdout.readline()))
            time.sleep(.5)
            assert v.pid==p.pid
            for turn in range(2):
                start=time.perf_counter()
                result=describe(v,engine,question,v.valid)
                required=('Meadow','18') if flag=='--price' else ('E403','denied')
                results.append(all(s.lower() in result.lower() for s in required))
                print(result,round(1000*(time.perf_counter()-start)),engine.ms,
                    engine.usage.get('prefill_duration_ttft'),psutil.Process(engine.proc.pid).memory_info().rss//1048576,flush=True)
        finally:
            p.terminate()
            p.wait()
    print('answer checks',results)
    assert all(results)
finally:
    engine.close()
