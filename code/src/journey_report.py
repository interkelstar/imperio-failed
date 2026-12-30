"""Generate the local trace viewer from synthetic test records only."""
import json
from pathlib import Path
from html import escape

cases='lab new holdout revise follow child dialog tabs edit image chrome explorer'.split()
out=Path('docs')
data=[json.loads(Path('.local/journey-'+name+'.json').read_text('utf8')) for name in cases]
assert all(d['case']==case for case,d in zip(cases,data))
(out/'journeys.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
html="""<!doctype html><meta charset="utf-8"><title>Imperio · Live traces</title>
<style>
body{background:#0d131e;color:#eff4fe;font:16px/1.48 'Segoe UI',sans-serif;max-width:1060px;margin:42px auto;padding:0 20px}
h1{font-size:34px;margin-bottom:0}small,a{color:#8fedd7}section{border:1px solid #29394c;background:#131e2c;border-radius:20px;padding:20px;margin-top:22px}
p{margin:8px 0;color:#c5d3e6}summary{cursor:pointer}h2{font-size:18px;margin:0 0 6px}
.axis{position:relative;margin:8px 0 0 145px;height:176px;background:repeating-linear-gradient(90deg,#253347 0 1px,transparent 1px 10%)}
b{position:absolute;height:17px;border-radius:4px;min-width:3px}i{position:absolute;font-style:normal;left:-145px;font-size:13px}
hr{position:absolute;top:0;height:100%;margin:0;border:0;border-left:1px dashed white;opacity:.65}
pre{font-size:12px;max-height:290px;overflow:auto;background:#0a121c;padding:12px}
</style><h1>Imperio · Live</h1><p>Local synthetic speech and Windows UI Automation. Hover for milliseconds from session start. The dashed line marks capture end. Each grid column spans 10% of the session.</p>
<small>Teal · active input &nbsp; / &nbsp; Violet · draft inference &nbsp; / &nbsp; Blue · final inference &nbsp; / &nbsp; Amber · dispatch and observation</small>"""
def timeline(events):
    duration=max(e['ms'] for e in events) or 1
    def pct(t): return round(t*100/duration,3)
    chart='<div class="axis">'
    for n,label in enumerate(('Audio','Speech revisions','UI observations','Draft planning','Final planning','Screen answer','Execution')):
        chart+=f'<i style="top:{25*n}px">{label}</i>'
    def bar(n,start,end,color,title):
        tip=escape(f'{title} · {start}–{end} ms',quote=True)
        return f'<b title="{tip}" style="top:{25*n}px;left:{pct(start)}%;width:{pct(end-start)}%;background:{color}"></b>'
    started={}
    for e in events:
        k,t=e['event'],e['ms']
        if k=='capture_end':
            chart+=bar(0,0,t,'#74e3ca','Audio')+f'<hr style="left:{pct(t)}%">'
        if k=='partial':
            chart+=bar(1,t,t,'#74e3ca',k)
        if k in ('ui','unchanged'):
            chart+=bar(2,t,t,'#94ecfb' if k=='ui' else '#4c6688',k)
        if k.endswith('_start'):
            started[k[:-6]]=t
        if k=='semantic_end':
            draft=e.get('partial')
            chart+=bar(3 if draft else 4,started['semantic'],t,'#b39dfb' if draft else '#73baff','Planning')
        if k in ('vision_end','read_end'):
            chart+=bar(5,started[k[:-4]],t,'#92b8ff',k)
        if k in ('dispatch','reviewed_dispatch','verified','handoff'):
            chart+=bar(6,t,t,'#ffc980',k)
    return chart+'</div><small>0 – '+str(duration)+' ms</small>'
for record in data:
    title=escape(record['case'].capitalize())
    status='PASS' if record['ok'] else 'REVIEW'
    html+=f'<section><h2>{title} · {status}</h2><p>'+escape(record['phrase'])+'</p>'
    html+='<p>Scripted approvals · '+escape(' / '.join(record['scripted']) or 'none')+'</p>'
    if 'before_interruption' in record:
        html+=timeline(record['before_interruption'])+'<p>Replacement request · '+escape(record['heard'])+'</p>'
    html+=timeline(record['events'])
    html+='<details><summary>Inspect evidence</summary><pre>'+escape(json.dumps(record,ensure_ascii=False,indent=2))+'</pre></details></section>'
(out/'journeys.html').write_text(html,'utf8')
