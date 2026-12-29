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
