"""One presentation per available gesture in the installed 0.2.27 trial."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'bench/lantern_holdout'
sys.path[:0] = [str(HERE),str(BASE),str(BASE/'acoustic')]
try:
    import runner as base
    import service
    import panel
    import bank
    import review
    from design import Study, check
finally:
    del sys.path[:3]
from runner import digest, write, LOCAL, APP, PYTHON, HOST

RESERVE = HERE/'seal.json'
ORIGINAL = base.boards.bind


def sources():
    files = ('trial.py','design.py','bank.py','panel.py','preview.py','review.py','protocol.md','deck.json')
    common = base.sources()
    for file in ('service.py','continuation.py'):
        path = BASE/'acoustic'/file
        common[path.relative_to(ROOT).as_posix()] = digest(path)
    return dict(shared=common, study={file:digest(HERE/file) for file in files})


def verify(expected):
    check(digest(RESERVE)==expected and json.loads(RESERVE.read_bytes())==sources(),
          'Reservation differs')
    return Study()


def inventory(path, expected, full):
    subject = base.paired.package(path,expected,full=full)
    data = json.loads(path.read_bytes())
    services = {p:d for p,d in data['files'].items() if Path(p).name.casefold() in service.NAMES}
    check(subject['version']=='0.2.27' and set(services)=={service.SERVICE})
    binary = APP/service.SERVICE
    check(binary.resolve(strict=True)==binary and digest(binary)==services[service.SERVICE])
    return dict(subject,service=services[service.SERVICE])


def group(suite,cases,probe):
    seen = set()
    for pos, case in enumerate(cases):
        key = case.key
        if case.follows:
            continue
        design = key[0],suite.fixture(key)['site']
        if probe and design in seen:
            continue
        seen.add(design)
        sequence = [case]
        if not probe:
            for other in cases[pos+1:]:
                if other.follows != sequence[-1].key:
                    break
                sequence.append(other)
        yield sequence


def run(suite, output, identity, reservation, probe):
    sys.path.insert(0,str(base.MARINA))
    import score as h
    check(h.HERE==base.MARINA and h.APP==APP and h.SUBJECT)
    cases = suite.configure(h)
    Browser, PageRecord = base.measured.observer(h,suite)
    Preview, PreviewRecord = panel.bind(h,ORIGINAL)
    ledger = output/'receipts.jsonl'
    keys, services = [],[]
    meta = dict(subject=identity,source=h.c.initial,reservation=reservation,probe=probe,
                host=Path(sys.executable).name,keys=keys,services=services)
    def exclusive(engine=None):
        service.inspect_service(engine,services)
    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x',encoding='utf8',newline='\n') as stream:
        # Reuse the board observer and approval gate. Only its synthetic child differs.
        stack.enter_context(patch.object(base.boards,'__file__',__file__))
        exclusive()
        engine = None
        if not probe:
            pcm, clips = bank.make(suite,reservation,write,False)
            write(output/'sound.json',clips)
            exclusive()
            runner = h.Navigation(stack)
            engine = runner.engine
            meta.update(backend=engine.backend,model=engine.model,native=True,bank=digest(bank.BANK))
        exclusive(engine)
        for sequence in group(suite,cases,probe):
            first = sequence[0]
            with base.fixture(h,suite,Browser,Preview,output,first.key) as (target,checksums):
                last = None
                for index,case in enumerate(sequence):
                    exclusive(engine)
                    key = case.key
                    task = suite.fixture(key)
                    target.fact = task['topic']
                    if probe:
                        before = target.observe()
                        time.sleep(.65)
                        after = target.observe()
                        fields = (('route','checked','legend','uia') if key[0]=='q' else
                                  ('tabs','documents','key','first_pair','y'))
                        check(all(before[k]==after[k] for k in fields),'Unstable probe')
                        row = dict(before=before,after=after,ok=True)
                    elif index and not last['ok']:
                        row = dict(ok=False,kind='dependency',blocked_by=case.follows)
                    else:
                        if index:
                            prior, current = last['after'],target.observe()
                            fields = ('key','order','y','documents','tabs','versions')
                            check(all(prior[k]==current[k] for k in fields),'Continuation source changed')
                        record = (PreviewRecord if key[0]=='q' else PageRecord)(case,target,pcm[key])
                        try:
                            row = runner.run(record,keep_context=index+1<len(sequence))
                            check(row.get('kind')!='scope' and row['pcm_sha256']==clips[key]['sha256'])
                            if index:
                                row['continued'] = all(prior[k]==row['before'][k] for k in fields)
                                row['ok'] &= row['continued'] and row['origin']==last['origin']
                        except Exception:
                            write(output/'interrupted.json',dict(key=key,before=record.before,
                                  events=record.events,blocked=record.blocked,reviews=record.reviews,
                                  attempts=record.attempted,status=record.status,lost=record.lost,
                                  labels=getattr(record,'labels',[]),uia=getattr(record,'probes',[]),
                                  ages=record.ages,lags=record.lags))
                            raise
                    if not probe:
                        row['clip'] = clips[key]
                    row.update(key=key,group=task['group'],gesture=task['gesture'],
                               voice=task['voice'],seed=suite.seed(key),checksums=checksums)
                    keys.append(key)
                    stream.write(json.dumps(row,ensure_ascii=False)+'\n')
                    stream.flush()
                    last = row
                    exclusive(engine)
                if not probe:
                    runner.host.panel.interrupt()
    exclusive()
    check(h.c.verify_imports())
    verify(reservation)
    check(len(keys)==5 if probe else keys==list(suite.TASKS))
    meta.update(complete=True,sha256=digest(ledger))
    write(output/'manifest.json',meta)


def main(args):
    check(sys.flags.isolated and sys.dont_write_bytecode and args)
    mode = args[0]
    if mode=='--reserve':
        check(HERE==LOCAL/'ripple-reserve')
        test = Study()
        for k in test.TASKS:
            if k.startswith('b'):
                test.build(k)
        write(RESERVE,sources())
        print(digest(RESERVE))
        return
    if mode=='--render':
        return bank.render(args[1],int(args[2]))
    if mode=='--prepare':
        check(Path(sys.executable).resolve()==base.sound.DEV and not bank.BANK.exists())
        suite = verify(args[1])
        base.exclusive()
        bank.make(suite,args[1],write,True)
        base.exclusive()
        bank.audit(suite,args[1])
        print('Bank',digest(bank.BANK))
        return
    check(mode in ('--audit','--check','--probe','--trial','--subject'))
    with patch.object(base,'__file__',__file__), patch.object(base,'inventory',inventory), \
            patch.object(base,'verify',verify), patch.object(base,'run',run), \
            patch.object(base.audit,'read',review.read):
        return base.main(args)


if __name__=='__main__':
    main(sys.argv[1:])
