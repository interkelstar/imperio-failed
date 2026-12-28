"""Verify installed replay receipts against their original input and new inventory.

The frozen study reviewers still determine each verdict. This additional
comparison measures changes in outcomes and checks paired input identity.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(path):
    meta=json.loads(path.with_suffix('.manifest.json').read_bytes())
    raw=path.read_bytes()
    require(meta['complete'] and meta['packaged'] and meta['native']
            and meta['sha256']==sha256(raw).hexdigest(), 'Incomplete or invalid replay')
    rows=[json.loads(line) for line in raw.splitlines()]
    require(len(rows)==len(set(r['case']['key'] for r in rows)), 'Duplicate case')
    return meta,rows


def summary(original,replay,inventory,checksum):
    media=inventory.read_bytes()
    require(sha256(media).hexdigest()==checksum.lower(),'Unexpected installation')
    package=json.loads(media)
    first,baseline=read(original)
    meta,rows=read(replay)
    require(first['harness']==meta['harness'],'Harness changed')
    require(all(package['files']['src/'+name]==digest for name,digest in meta['source'].items()),
            'Wrong application source')
    require({'desk_session.py','desk_actions.py','imperio_desktop.py'} <= meta['source'].keys(),
            'Missing application identity')
    require(len(rows)==len(baseline),'Missing case')
    improved,regressed,paired,changed,unpaired=[],[],[],[],[]
    for old,new in zip(baseline,rows):
        key=old['case']['key']
        require(old['case']==new['case'] and old.get('activation')==new.get('activation'),key)
        if old.get('full_audio') and new.get('full_audio'):
            require(old['pcm_sha256']==new['pcm_sha256'],key+' different waveform')
            paired.append(key)
        else:
            unpaired.append(key)
        if old['ok']!=new['ok']:
            (improved if new['ok'] else regressed).append(key)
        if old.get('sent')!=new.get('sent') or old.get('route')!=new.get('route'):
            changed.append(key)
    goals=[r for r in rows if r['case']['transitions']]
    success=[r for r in goals if r['ok']]
    def keys(test):
        return [r['case']['key'] for r in rows if test(r)]
    def mid(values):
        return round(median(values),1) if values else None
    def delay(ref,step=0):
        return mid([r['times'][step]-(r[ref] if ref else 0) for r in success])
    return dict(version=package['version'],sha256=meta['sha256'],paired=len(paired),
                unpaired=unpaired,scheduled=len(rows),before=sum(r['ok'] for r in baseline),
                complete=sum(r['ok'] for r in rows),goals=len(goals),positive=len(success),
                improved=improved,regressed=regressed,effects_changed=changed,
                scripted=sum(bool(r.get('reviews')) for r in success),
                early_success=[r['case']['key'] for r in success if r['early']],
                any_early=keys(lambda r:r.get('early')),
                incomplete_effect=keys(lambda r:not r['ok'] and (r.get('sent') or r.get('route'))),
                negative_effect=keys(lambda r:not r['case']['transitions'] and
                                     (r.get('sent') or r.get('route') or r.get('reviews'))),
                concerns=keys(lambda r:any(r.get(k) for k in ('blocked','extra','timeout','faults',
                                                              'wrong_motion','wrong_selection'))),
                first_activation_ms=delay(None),first_end_ms=delay('speech_end'),
                last_end_ms=delay('speech_end',-1),
                peak_age_ms=round(max(r.get('peak_age_ms') or 0 for r in rows),1))


if __name__=='__main__':
    args=ArgumentParser()
    args.add_argument('original',type=Path)
    args.add_argument('replay',type=Path)
    args.add_argument('inventory',type=Path)
    args.add_argument('checksum')
    print(json.dumps(summary(**vars(args.parse_args())),ensure_ascii=False))
