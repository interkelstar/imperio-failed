"""Replay the released acoustic decisions without language inference or desktop access."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from threading import Event

from desk_session import freeze, lost_constraint, reconcile, automatic_text
from next_giga import Worker

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'loom':'cd89548838db556254b43febcc107e5515c8ba45767b54597781bf006e55f232',
    'tide':'4a9904b04e00cd7126c7ce633f21cd1655621f95bf0c3dd1c504b660402a79f1',
    'ring':'ff31e97217b1cfd88c77cc2228000a91dcdf9770fad960ad5fe48dd37976af7e',
    'mailroom':'40522002437040fa657a80be49dd9208d112948ff31c32ffe89444068ccd2785',
    'marquee':'487a535c9ed017a8f2a179dd3d6ebfcd88c18e05b7fb7e8e029f5fbe2ed01741',
}


def inputs():
    for suite,digest in PINS.items():
        folder = ROOT/'bench'/(suite+'_holdout')
        raw, = (f.read_bytes() for f in (folder/'evidence').glob('trial-*.jsonl')
                if sha256(f.read_bytes()).hexdigest()==digest)
        audio = json.loads(subprocess.check_output(
            [sys.executable,'-I','-B','-X','utf8',str(folder/'sound.py'),'--render'],
            stdin=subprocess.DEVNULL,timeout=140,creationflags=subprocess.CREATE_NO_WINDOW))
        for line in raw.splitlines():
            row = json.loads(line)
            if not row.get('full_audio'):
                continue
            key=row['case']['key']
            pcm=b64decode(audio[key][0])
            assert sha256(pcm).hexdigest()==row['pcm_sha256'],key
            final=[data[0] for _,e,data in row['events'] if e=='speech' and data[1]]
            if len(final)!=1:
                print('outside single-utterance path',key,file=sys.stderr)
                continue
            yield pcm,dict(key=key,suite=suite,reference=' '.join(row['case']['phrase']),
                           installed=final[0],effect=row['case']['transitions'],ok=row['ok'])


def run():
    clips=list(inputs())
    print('PCM',len(clips),flush=True)
    worker=Worker(desktop=True)
    try:
        for pcm,row in clips:
            with worker.decoding(Event()) as fresh:
                decoder=fresh()
                revisions=[]
                for i in range(0,len(pcm),1280):
                    words=decoder.feed(pcm[i:i+1280])
                    if words and (not revisions or words!=revisions[-1]):
                        revisions.append(words)
                primary=decoder.finish_window()
                extra=decoder.refinement
                padding=list(dict.fromkeys(decoder.padding_text))
                result,conflict=reconcile(primary,extra)
                veto=any(lost_constraint(s,primary) for s in revisions[-1:]+padding)
                print(json.dumps(dict(**row,primary=primary,extra=extra,
                      last=revisions[-1:],padding=padding,conflict=conflict,veto=veto,
                      guarded=freeze(primary) or freeze(extra),same=row['installed']==automatic_text(result)),
                      ensure_ascii=False),flush=True)
    finally:
        worker.close()


if __name__=='__main__':
    assert (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
            and Path(sys.executable).resolve()==ROOT/'.local/py/python.exe')
    run()
