"""Render synthetic fixture timelines only. No user audio, screen or transcripts."""
from pathlib import Path
import csv,html,json


def render():
    runs=[json.loads(Path('.local/live-'+k+'.json').read_text(encoding='utf8')) for k in 'ABUCDXEGQNR']
    assert all(r['ok'] for r in runs)
    x=next(r for r in runs if r['case']=='X')
    assert [e['event'] for e in x['events'] if e['event'] in ('vision_start','vision_end','stale_visual')]==[
        'vision_start','vision_end','stale_visual','vision_start','vision_end']
    with Path('docs/live-events.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames='case ms event version revision final words count pixels step'.split(),lineterminator='\n')
        writer.writeheader()
        for row in runs:
            for ev in sorted(row['events'],key=lambda x:x['ms']):
                writer.writerow(dict(case=row['case'],**ev))
    Path('docs/live-results.json').write_text(json.dumps([{k:v for k,v in row.items() if k!='events'}
        for row in runs],ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    content=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Imperio · active session traces</title>
<style>body{background:#101820;color:#eef6fa;font:16px system-ui;margin:4vw auto;max-width:1080px;padding:0 12px}
h1{font-size:clamp(24px,5vw,47px);letter-spacing:-.04em}section{background:#192633;border-radius:16px;padding:18px;margin:18px 0}
summary{cursor:pointer;font-weight:600}small,p{color:#bed1dc}svg{width:100%;margin-top:16px}text{fill:#bed1dc;font:14px system-ui}
pre{overflow:auto;max-height:270px;font-size:13px}circle:hover{stroke:white;stroke-width:3}b{color:#76e3ca}</style>
<h1>Imperio · active session traces</h1><p>18 Dec 2026 · Synthesized voice, real Windows controls and local inference. No scripted approvals.
Each chart uses its own millisecond scale. The vertical line marks estimated speech end. Hover over events or expand a log for exact times.</p>''']
    lanes=[('Capture','#82c2ff'),('Speech recognition','#6fdfc9'),('UI observation','#d3acff'),
           ('Intent / planning','#e3c068'),('Inference','#ff9e7d'),('Dispatch / verify','#71e994')]
    for row in runs:
        events=sorted(row['events'],key=lambda x:x['ms'])
        duration=max(row['end'],events[-1]['ms'])+100
        xcoord=lambda t:165+820*t/duration
        content.append('<section><b>'+row['case']+'</b> · '+html.escape(row['phrase'])+'<p>'+
                       html.escape(' → '.join(row['actions']+row['result']))+'</p><svg viewBox="0 0 1010 236">')
        for i,(label,color) in enumerate(lanes):
            y=30+31*i
            content.append(f'<text x="0" y="{y+5}">{label}</text><path d="M165 {y}h820" stroke="#384c5b"/>')
        for i in range(6):
            t=round(i*duration/5)
            content.append(f'<text x="{xcoord(t)}" y="221" text-anchor="middle">{t}</text>')
        content.append(f'<path d="M{xcoord(row["signal"])} 10v185" stroke="white" stroke-dasharray="3 4"/>')
        points={'capture_start':0,'capture_end':0,'partial':1,'revision_start':1,'revision_end':1,
                'ui':2,'unchanged':2,'intent':3,'correction':3,'plan':3,'prefix_start':4,'prefix_end':4,
                'vision_start':4,'vision_end':4,'stale_visual':4,'dispatch':5,'verified':5}
        ends={'capture_end':'capture_start','prefix_end':'prefix_start','revision_end':'revision_start',
              'vision_end':'vision_start','verified':'dispatch'}
        starts={}
        for ev in events:
            key,t=ev['event'],ev['ms']
            starts[key]=t
            if key not in points:
                continue
            lane=points[key]
            y=30+31*lane
            color=lanes[lane][1]
            if key in ends:
                start=xcoord(starts[ends[key]])
                content.append(f'<rect x="{start}" y="{y-4}" width="{xcoord(t)-start}" height="8" fill="{color}" opacity=".55"/>')
            radius=2 if key=='unchanged' else 5
            if key in ('correction','stale_visual'):
                color='#ff6579'
            content.append(f'<circle cx="{xcoord(t)}" cy="{y}" r="{radius}" fill="{color}"><title>{key} · {t} ms</title></circle>')
        content.append('</svg><details><summary>Event log</summary><pre>'+html.escape('\n'.join(
            (str(e['ms']).rjust(6)+' ms   '+e['event']+'   '+'  '.join(f'{k}={v}' for k,v in e.items() if k not in ('ms','event'))).rstrip()
            for e in events))+'</pre></details></section>')
    Path('docs/live-timeline.html').write_text('\n'.join(content)+'</html>\n',encoding='utf8')

if __name__=='__main__':
    render()
