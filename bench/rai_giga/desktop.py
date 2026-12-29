"""Verify the shipped speech worker's binary input protocol against the original PCM digests."""
from base64 import b64decode
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from struct import pack
import sys
import tempfile
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('study_cpu',HERE/'run.py')
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
SOURCE = '34c32218fb6d90d87bed73409398249528e5e94e22130c3be4408855c2e9892f'
EXTRA = 'fd47aadf2784ab03ee60600fa42b7dff00ffcf1df74c65081308c26f7af9a2be'


def build(bank,baseline):
    # The transcript is still the unstripped original service result here.
    expected,wire = [], bytearray()
    for order in (list(bank),list(reversed(bank))):
        for key in order:
            row = baseline[key]
            wire += pack('<i',-1)
            expected.append(('reset',0,0))
            data = bank[key]+bytes(4*1280)
            for i,packet in enumerate(row['packets']):
                frame = data[1280*i:1280*(i+1)]
                assert len(frame)==1280
                wire += pack('<i',1280)+frame
                expected.append(tuple(packet))
            assert len(data)==1280*len(row['packets'])
            wire += pack('<i',-2)
            expected.append((*row['final'],row['rescore']))
    assert len(expected)==3526+48*2
    return wire, expected


def main(args):
    assert args in (['--check'],['--live'],['--child','serve'])
    run.SOURCE = run.PINS[run.ROOT/'src/next_giga.py'] = SOURCE
    run.PINS[run.ROOT/'src/desk_encoder.py'] = EXTRA
    study,ref = run.setup()
    if args[0]=='--child':
        assert sys.stdin.buffer.read(3)==b'GO\n'
        import next_giga as g
        assert Path(g.__file__)==run.ROOT/'src/next_giga.py'
        g.serve(desktop=True)
        assert Path(sys.modules['desk_encoder'].__file__)==run.ROOT/'src/desk_encoder.py'
        return
    sys.path.insert(0,str(study.ACOUSTIC))
    import recover
    assert Path(recover.controller.__file__).resolve()==study.ACOUSTIC.parent/'run.py'
    assert list(recover.verify_selection()[0])==list(ref)
    previous = run.LOCAL/'giga-load-tlidrm59/0-stock.json'
    assert run.digest(previous)==run.STOCK
    base = json.loads(previous.read_bytes())
    study.verify([base])
    if args==['--check']:
        return
    from memory_edge import owner
    with owner():
        out = Path(tempfile.mkdtemp(prefix='giga-load-',dir=run.LOCAL))
        print(out,flush=True)
        study.check(full=True)
        packed,renders = study.clips(ref,out)
        bank = {k:b64decode(v,validate=True) for k,v in json.loads(packed).items()}
        assert list(bank)==list(ref)
        assert all(sha256(data).hexdigest()==ref[k]['planned_pcm'] for k,data in bank.items())
        wire, expected = build(bank,base['rows'][0])
        with patch.object(study,'__file__',__file__):
            raw, budget = study.spawn(out,'serve',bank=bytes(wire))
        ready,*lines = raw.splitlines()
        assert ready==b'ready' and len(lines)==len(expected)
        ns = []
        for i,(line,want) in enumerate(zip(lines,expected,strict=True)):
            elapsed,text,lexical,complete,*other = json.loads(line)
            digest = lambda t: sha256(t.encode()).hexdigest()
            result = (text if want[0]=='reset' else digest(text), lexical, complete, *map(digest,other))
            assert type(elapsed) is int and elapsed>0 and result==want, i
            ns.append(elapsed)
        data = dict(script=run.digest(Path(__file__)),source=SOURCE,geometry=EXTRA,stock=run.STOCK,
                    monitor=budget, renders=renders, responses=len(ns), maximum_ms=max(ns)/1e6)
        run.save(out,'verified.json',data)
        print(data,flush=True)


if __name__=='__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        raise SystemExit('Run with -I -B -X utf8')
    main(sys.argv[1:])
