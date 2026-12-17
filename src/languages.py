"""Extra language smoke tests. Uses local Windows SAPI and eSpeak NG."""
import pywin32_bootstrap
import win32com.client as com
from speech import Model, Decoder
from fixtures import synth
from commands import parse

v = com.Dispatch('SAPI.SpVoice')
def english(text):
    stream = com.Dispatch('SAPI.SpMemoryStream')
    stream.Format.Type = 18
    v.AudioOutputStream = stream
    v.Speak(text)
    return bytes(stream.GetData())

for lang,cases in {
    'en': [('open downloads','downloads'),
           ('open downloads and show the latest PDF no the second PDF','pdf2'),
           ('open calculator','calculator'),('open bluetooth settings','bluetooth'),
           ('open notepad','notepad')],
    'pl': [('otwórz pobrane','downloads'),('otwórz kalkulator','calculator')]
}.items():
    model=Model(lang)
    for phrase,expected in cases:
        pcm = english(phrase) if lang=='en' else synth(lang,phrase)
        d=Decoder(model)
        for i in range(0,len(pcm),1280):
            d.feed(pcm[i:i+1280])
        text=d.feed(None)
        print(lang,expected,repr(text),parse(text)==expected)
