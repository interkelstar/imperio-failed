# Additional local language model comparison

The [on-device study](https://huggingface.co/blog/Bronsn/tiny-facade)
reports structured tool calls with the Tiny Aya family. The
[global model](https://huggingface.co/CohereLabs/tiny-aya-global)
covers Russian. Test the publisher's
[Q4_K_M weights](https://huggingface.co/CohereLabs/tiny-aya-global-GGUF/tree/a602ea7eeec3a4ad6f77a1b8cf6a53512824922b)
in a private non-commercial research comparison only. Cohere Labs,
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
No edits, redistribution or product packaging. [Fetch](Prepare-TinyAya.ps1)
the data without accounts or downloaded code. The much smaller Russian
[GigaEdge-LLM](https://huggingface.co/ai-sage/GigaEdge-LLM) explicitly
specializes in smart home automation including a domain-specific pruned
vocabulary. No evidence that it transfers to unseen desktop controls.
No timing or accuracy claim about that model here.

## Predeclared test

[aya.py](aya.py) uses the desktop source at d4e3dcd, the private local
signed b13219 runtime, the actual ordered planner and both speech role
checks on every utterance, regardless of earlier verdicts. For parity
with [expanded.py](expanded.py), use the original browser prompt
without location history on the published 20 ordered cases, 15 further
cases and 25 refusals. Include both projected vetoes in the screened
counts. Measure plan and veto time separately with the same cache and
order for the two engines. Include load, memory and endpoint checks.
Measure only typed proposals without the controller, UI or ASR.
No effects are possible. This cannot establish task success.

Advance to a separate semantic evaluation only if the alternative
produces more exact positive sequences after both checks, zero admitted
wrong sequences including the abstentions, and lower median complete
plan latency than E4B. Reject invalid or incomplete runs. No change
to the installed worker, planner or permissions.

Run separately with -I -B -X utf8 and the development interpreter.
Use --check for the input sets only, --aya for the pinned alternative
and --e4 for the existing model.

## Context fit before the comparison

The original 15-slot setup at d2ea9ef failed in _reserve_public on
Tiny Aya. The model-specific public instructions exceeded the per-slot
or aggregate budget before the first prompt. The monitor also observed
NoSuchProcess during teardown. No orphan afterward. See the startup
failure in .local/independent/ayalab34/waya.txt.

Use the first six physical slots for both models, including all three
that receive these queries (0, 2 and 5). Only unused instructions are
omitted. Keep the 14,336-token allocation, 4,096 per-slot limit and
6,144 check reservation, all actual query strings, bias and refusal
criteria unchanged. Both engines use this smaller study configuration.
Startup and answers need separate validation in the full app.


## Six-slot comparison · 29 December 2026

**Reject.** The 8cbe395 run used the same six physical slots for both.
There were 25 positive references across the two ordered groups.
The other 35 references expected Wait or Stop, including all 25 in
the separate refusal group. The raw sequence metric only allows
Stop instead of Wait in that third group. The screened counts below
require a proposed active sequence and **both** speech checks clear.
A wrong sequence on a positive counts as wrong too. These are isolated
model decisions without grounding, policy dispatch or execution.

| Model | Ordered /20 | Further /15 | Refusals /25 | Screened exact positives /25 | Screened wrong | Of which inappropriate /35 |
|---|---:|---:|---:|---:|---:|---:|
| Tiny Aya | 8 | 4 | 6 | 9 | 41 | 25 |
| E4B | 18 | 11 | 13 | 21 | 15 | 14 |

| Model | Ready s | First token ms | Plan ms | Both checks ms | Worker private MiB | Min commit margin MiB |
|---|---:|---:|---:|---:|---:|---:|
| Tiny Aya | 12.93 | 298.5 | 456.57 | 574.25 | 3,829 | 4,875 |
| E4B | 10.12 | 198.0 | 423.21 | 391.91 | 6,656 | 2,071 |

The three request timings are separate medians. Both workers reached
100% sampled compute activity on the Radeon adapter, LUID 0x134FC.
No external endpoint sampled. Clean exits. Tiny Aya used less memory
but missed all three admission criteria. The negative control count
also precludes trusting E4B by itself. Neither experiment measures the
actual application's refusal rate. No new product dependency.

* .local/independent/ayalab34b/waya.txt SHA-256
  b208100eb1509843d72f938c8318ae7ef46e8c67919027e7bbfc97f0269e07e7
* .local/independent/ayalab34c/we4.txt SHA-256
  36ffe3e6c26094a5ab3ee62b1ee1c29b5a12a0a90de6551a0bd1b33c4af9411c
