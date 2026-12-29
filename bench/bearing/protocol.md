# Separating a requested outcome from the source page

Compare the local Gemma 4 E4B Q4_0 and the publisher's
[QVikhr-3-4B-Instruction Q4_K_M](https://huggingface.co/Vikhrmodels/QVikhr-3-4B-Instruction-GGUF/tree/ab5a2e9090cd1643ea48f3eb86d7b8fde8df8db6).
[QVikhr](https://huggingface.co/Vikhrmodels/QVikhr-3-4B-Instruction) is
based on Qwen3 4B and trained on Russian material. The publisher marks
both repositories Apache-2.0. The [preparation script](../engine/Prepare-Vikhr.ps1)
verifies size and SHA-256 from the GGUF repository. Only the local
development environment uses this file. No model-specific code is run.

Use a new independent set of twelve six-tab scenes with four requests
per scene. Each set includes a visit, a visit and research at that
destination, a question about the current page and a negative. Freeze
[the prompts and comparison](compare_goals.py) before reading the set.
Run under the same signed local worker with Vulkan and its own template.
The four outcomes use a single public instruction in Russian. No
candidate titles are provided to this first model call. The second
model call identifies the requested destination separately, including
the current page and a null option. Run both for every request. For
all positive visits also remove the target and reverse the order of
noncurrent candidates. No choice from the screen can add an operation.

Report correct purpose, independent address, joint result, false visits,
false current-page lookups, order changes and target-absent false
positives. A stable hit requires correct purpose and address in both
orders and no visit after removal. Each model sees the same shuffle.
Clear dynamic prompts between requests. Time the base calls including
transport but excluding reset, reversal and removal. Monitor connections,
CPU, GPU and memory. No speech decoder, evidence solver, execution,
postcondition checks or application observation. A candidate for a live
**shadow** comparison needs at least 18/24 stable visits, 10/12 correct
current lookups and all 12 negatives correct with no wrong visits,
no removal errors and a median of at most 500 ms across the two
base calls. Otherwise keep the results as diagnostic only.
