"""Read-only synthetic speech check for the first Imperio hands-on. No OS actions."""
import audioop
from speech import ROOT, Model, Decoder
from open_speech import Revision
from piper import PiperVoice
import time,os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
voice=PiperVoice.load(str(ROOT/'.local/voice.onnx'))
def sample(text):
    pcm=b''.join(chunk.audio_int16_bytes for chunk in voice.synthesize(text))
    return audioop.ratecv(pcm,2,1,voice.config.sample_rate,16000,None)[0]
cases=[
    ('Открой новую вкладку. Вернись на прошлую. Листай вниз. Ещё. Стоп. Чуть выше.',),
    ('Открой новую вкладку', 'Вернись на прошлую', 'Листай вниз', 'Ещё', 'Стоп', 'Чуть выше'),
    ('Включи звук, нет, сводку.',),
    ('Не открывай новую вкладку.',)
]
samples=[]
for parts in cases:
    chunks=[sample(x) for x in parts]
    clip=bytes(8000).join(chunks)
    samples.append(clip)
    print("SAMPLE",len(clip)//32, "ms", "chunks",[len(c)//32 for c in chunks],flush=True)
model=Model('ru')
for i,c in enumerate(samples):
    d=Decoder(model,True)
    prev=''
    for j in range(0,len(c),1280):
        s=d.feed(c[j:j+1280])
        if s!=prev and i<2:
            print("PARTIAL",min(j+1280,len(c))//32,s)
        prev=s
    print("VOSK",i,d.feed(None),flush=True)
del d,model
for size,folder in [('base','.local/asr'),('small','.local/small')]:
    if not (ROOT/folder/'model.bin').is_file(): continue
    w=Revision(ROOT/folder)
    for i,c in enumerate(samples):
        t=time.perf_counter()
        print(size,i,w.decode(c,'ru'),round((time.perf_counter()-t)*1000),flush=True)
    del w
