"""Can a provisional end from a cloned GigaAM stream precompute the next text?

No actuation. The owner continues its unmodified stream. Only exact subsequent
matches on real unsealed revisions are useful. No future samples reach a copy.
"""
import copy
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock, process_time

sys.path.insert(0,str(Path(__file__).parent))
from compare import PACKET, offline, packets
from quantized import emit, quantize
from next_giga import DesktopDecoder, load


def branch(d):
    import torch
    with torch.inference_mode():
        probe = copy.copy(d.stream)
        probe.decoder_states = copy.deepcopy(probe.decoder_states)
        probe.encoder_state = copy.deepcopy(probe.encoder_state)
        if probe._wave is not None:
            probe._wave = probe._wave.clone()
        return d.text+probe.flush()[d.head].text


def trial(model, pcm, end, draft):
    d = DesktopDecoder(model)
    live, previews, elapsed, backlog = [], [], [], []
    now = 0
    cpu = process_time()
    for off in range(0,len(pcm),PACKET):
        arrival = (off+PACKET)/32
        backlog.append(max(0,now-arrival))
        start = clock()
        actual = d.feed(pcm[off:off+PACKET])
        d.markers()
        now = max(now,arrival)+(clock()-start)*1000
        if actual and (not live or actual != live[-1][1]):
            live.append((now,actual))
        if draft and arrival >= 320 and arrival%160 == 0:
            t = clock()
            probe = branch(d)
            elapsed.append(1000*(clock()-t))
            now += elapsed[-1]
            if probe and probe != actual and (not previews or probe != previews[-1][1]):
                previews.append((now,probe))
    return dict(cpu=process_time()-cpu, live=live, texts=[s for _,s in live]+[d.finish()],
                previews=previews, cost=elapsed, max_wait=max(backlog))


def run():
    sys.addaudithook(offline)
    clips = list(packets())
    model = load()
    model.encoder,model.heads['e2e'] = quantize(model)['int8']
    elapsed, leads, savings = [], [], []
    total = drafts = covered = base = best = 0
    cpus = [0.,0.]
    max_age = [0.,0.]
    for k,(clip,pcm,first,end) in enumerate(clips):
        runs = {}
        for mode in (k%2,1-k%2):
            r = runs[mode] = trial(model,pcm,end,mode)
            cpus[mode] += r['cpu']
            max_age[mode] = max(max_age[mode],r['max_wait'])
        if runs[0]['texts'] != runs[1]['texts']:
            raise RuntimeError('Branch affected live text')
        r = runs[1]
        elapsed += r['cost']
        times = {s:t for t,s in reversed(r['previews']) if t<end}
        drafts += len(times)
        # Compare against a model that can begin immediately and is always
        # correct, 228 ms to a first tool plus 100 ms to verify the surface.
        # The real model can process only one request at a time.
        improved = 0
        for n,(t,s) in enumerate(r['live']):
            if t >= end or len(s)<5:
                continue
            total += 1
            due = min(end, r['live'][n+1][0] if n+1<len(r['live']) else end)
            normal = t+228+100 < due
            base += normal
            lead = t-times.get(s,t)
            projected = max(t,t-max(lead,0)+228)+100 < due
            equivalent = runs[0]['live'][n][0]
            savings.append(equivalent+228-max(t,t-max(lead,0)+228))
            best += projected
            if lead > 0:
                leads.append(lead)
                if projected and not normal:
                    improved += 1
        covered += bool(improved)
        emit('clip',key=clip.key,digest=sha256(pcm).hexdigest()[:10], extra_windows=improved)
    emit('forecast', clips=len(clips),seconds=sum(c[-1] for c in clips)/1000,
         drafts=drafts,revisions=total,early_exact=len(leads),lead_ms=median(leads) if leads else None,
         lead_over_100=sum(t>100 for t in leads), lead_over_200=sum(t>200 for t in leads),
         baseline_windows=base,forecast_windows=best,clips_with_extra=covered,
         median_savings_ms=median(savings),median_cost_ms=median(elapsed),peak_cost=max(elapsed),
         cpu_seconds=cpus,peak_queue_ms=max_age)


if __name__ == '__main__':
    run()
