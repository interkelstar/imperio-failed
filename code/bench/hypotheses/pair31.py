"""Reproduce the installed .30 diagnostic on .31, then pair by clip and PCM."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from types import ModuleType


HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1]/'.local'
BASE = LOCAL/'hypotheses-1798524072467166600'
PIN = '3ad2876689cc69393daecdd27f21f4e1c48ee08adb5874e54eeaada8138b5d5d'
VERSION = '0.2.31'


def require(ok, message='Unexpected paired evidence'):
    if not ok:
        raise RuntimeError(message)


def pinned(path, sha):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == sha, 'Unexpected '+path.name)
    return raw


def harness():
    # Only the historical diagnostic is adapted. Never execute code from
    # the operator's inventory, an output directory or an unpinned journal.
    baseline = json.loads(pinned(BASE/'manifest.json', PIN))
    scripts = {name:pinned(HERE/name, sha) for name,sha in baseline['scripts'].items()}
    sys.path.insert(0,str(HERE))
    try:
        import replay as old
        import compare31 as metrics
    finally:
        sys.path.pop(0)
    require(old.HERE == HERE and old.ref.HERE == HERE and Path(metrics.__file__).parent == HERE)
    require(sha256((HERE.parent/'revision/startup_trace.py').read_bytes().replace(b'\r\n',b'\n')
                   ).hexdigest() == old.TRACE == baseline['startup_trace'])
    code = scripts['replay.py'].decode('utf8')
    stop = 'proposal.source.key == reading.key'
    require(code.count("'0.2.30'") == 2 and code.count(stop) == 1)
    code = code.replace("'0.2.30'", repr(VERSION)).replace(stop, 'proposal.source.same_input(reading)')
    trial = ModuleType('replay31')
    trial.__file__ = old.__file__
    exec(compile(code, '<pinned Cirrus replay .31>', 'exec'), vars(trial))
    require(trial.ref is old.ref and old.LOCAL == LOCAL == trial.LOCAL)
    return old, trial, metrics


def records(h, folder, suite, info, pin):
    meta = json.loads(pinned(folder/'manifest.json',pin))
    # Run every inherited audit, including frame counts, ownership and
    # shutdown, before using the raw records in a separate calculation.
    with redirect_stdout(io.StringIO()):
        h.audit(folder,suite,info)
    rows = list(map(json.loads, pinned(folder/'rows.jsonl',meta['files']['rows.jsonl']).splitlines()))
    trace = list(map(json.loads, pinned(folder/'resources.jsonl',meta['files']['resources.jsonl']).splitlines()))
    require(len(rows) == 24 and len([t for t in trace if t['event']=='forget_end']) == len(rows))
    return rows, dict(manifest=pin, backend=meta['backend'], subject=meta['subject'],
                      source=meta['source'], ram_min_mib=min(t['available'] for t in trace),
                      commit_min_mib=min(t['headroom'] for t in trace))


def self_check(metrics, rows, suite):
    data = metrics.compare(rows,rows,suite)
    group = data['groups']['all']
    totals = group['old']
    require(totals == group['new'] and totals['n'] == 24)
    require(all(t['n']==0 or (t['median']==t['maximum']==0 and not t['lost'] and not t['gained'])
                for t in group['paired_ms'].values()))
    require(totals['flags']['exact_text']==13 and totals['flags']['lost_guard']==5
            and totals['flags']['available']==19 and totals['flags']['match']==6)
    known = dict(speech=443,drafts=237,early=197,early_active=81,early_key_active=13,
                 early_stale_key=68,early_current_complete=4,early_suitable=0)
    require(all(totals['publications'][k]==v for k,v in known.items()))
    require(round(totals['delays']['first_text_ms']['median'],1)==731.9)
    require(metrics.edits(['a','b'],['b']) == metrics.edits(['a'],['b']) ==
            metrics.edits(['a'],['a','b']) == 1)
    # Hold the exact key fixed and give the final proposal an older
    # revision, as in an A-B-A transcript. Key-only readiness is insufficient.
    first = rows[0]
    last = first['proposals'][-1]
    twin = dict(first['speech'][-1],value=dict(first['speech'][-1]['value'],revision=-1))
    cold = dict(first, speech=[twin,*first['speech']],
                proposals=[dict(last,revision=-1)])
    result = metrics.clip(cold,suite)
    require(result['flags']['frozen_match'] and not result['flags']['available']
            and result['delays']['first_suitable_ms'] is None)
    require(metrics.clip(dict(first,proposals=[dict(last,complete=False)]),suite)
            ['delays']['first_complete_route_ms'] is None)
    changed = metrics.compare(rows,[cold,*rows[1:]],suite)
    movement = changed['groups']['all']['paired_ms']['match_after_end_ms']
    require(movement['n']==5 and movement['lost']==[first['key']] and not movement['gained'])
    print('Inert replay audit and paired checks passed', totals['publications'], totals['flags'])


def bind(h, inventory, digest, source):
    inventory = Path(inventory).resolve(strict=True)
    require(inventory.name=='installed.json' and inventory.parent.parent == LOCAL/'delivery'
            and inventory.parent.name.startswith('release-'))
    require(re.fullmatch('[a-f0-9]{64}',digest) and re.fullmatch('[a-f0-9]{40}',source))
    inv = json.loads(pinned(inventory,digest))
    require(inv['version']==VERSION and source!=h.SOURCE)
    h.INVENTORY, h.INSTALL, h.SOURCE = inventory, digest, source
    old_stamp = h.stamp
    def stamp():
        return dict(old_stamp(), baseline=PIN, paired_scripts={name:h.digest(HERE/name) for name in
                    ('pair31.py','compare31.py','pair31.md')})
    h.stamp = stamp
    return inv


def paired(h, metrics, inv, original, folder, suite, info, *, write):
    folder = folder.resolve(strict=True)
    require(folder.parent == LOCAL and re.fullmatch('hypotheses-[0-9]+',folder.name) and folder != BASE)
    pin = h.digest(folder/'manifest.json')
    meta = json.loads(pinned(folder/'manifest.json',pin))
    files = inv['files']
    require(meta['subject'] == dict(inventory=h.INSTALL, version=VERSION, product=inv['product'],
                verified_files=len(files), host=files['bin/Imperio.exe'],
                service=files['.local/desk-engine/signed/llama-app.exe']))
    require({'desk_session','desk_intent','desk_engine','desk_resident','next_giga'} <= meta['modules'].keys()
            and all(files['src/'+n+'.py']==v for n,v in meta['modules'].items()))
    rows, profile = records(h,folder,suite,info,pin)
    baseline, old_profile = original
    report = metrics.compare(baseline,rows,suite)
    report.update(baseline=old_profile, candidate=profile,
                  same_backend=profile['backend']==old_profile['backend'])
    output = folder/'paired31.json'
    if write:
        h.write(output,report)
    require(json.loads(output.read_bytes())==report)
    print('manifest',pin,'paired31.json',h.digest(output),'same_backend',report['same_backend'])
    print('candidate',profile)
    for k in ('decoder_changed','publications_changed','seal_changed'):
        print(k,[p['key'] for p in report['pairs'] if p[k]])
    for group in ('all','positive','independent','dependent','negative','missing','independent_read'):
        result = report['groups'][group]
        print(group, 'old, new')
        for side in ('old','new'):
            section = result[side]
            print('n',section['n'],'WER',round(section['wer'],4),'flags',section['flags'],
                  'early suitable clips',section['clips_with']['early_suitable'])
            if group=='all':
                print(section['publications'])
        if group in ('all','positive','independent'):
            for k in ('first_text_ms','first_suitable_ms','first_complete_route_ms','first_ready_after_end_ms',
                      'sealed_after_end_ms','match_after_end_ms'):
                print(k, 'paired .31 minus .30', result['paired_ms'][k])


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--run', nargs=3, metavar=('INVENTORY','SHA256','SOURCE'))
    action.add_argument('--audit', nargs=4, metavar=('INVENTORY','SHA256','SOURCE','JOURNAL'))
    args = parser.parse_args(argv)
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    old, h, metrics = harness()
    sys.addaudithook(h.offline)
    c, suite, info = h.ref.archive()
    require(c.base.PYTHON == h.APP/'.local/py/python.exe' and c.APP == h.APP)
    original = records(old,BASE,suite,info,PIN)
    require(original[1]['subject']['version']=='0.2.30' and original[1]['backend']=='vulkan')
    self_check(metrics,original[0],suite)
    if args.check:
        return
    inventory, sha, commit = (args.run or args.audit)[:3]
    inv = bind(h,inventory,sha.lower(),commit.lower())
    if args.run:
        # Reuse the original exclusive run and all its post-run guards.
        # The comparison starts only after run() has audited the manifest.
        folders = []
        audit = h.audit
        def capture(folder,suite,info):
            audit(folder,suite,info)
            folders.append(folder)
        h.audit = capture
        try:
            h.run(c,suite,info)
        finally:
            h.audit = audit
        folder, = folders
    else:
        folder = Path(args.audit[-1])
    paired(h,metrics,inv,original,folder,suite,info,write=bool(args.run))


if __name__ == '__main__':
    main(sys.argv[1:])
