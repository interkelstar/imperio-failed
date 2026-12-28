# CPU inference of intent from a proposed effect

## Decision

Keep the tested natural language inference (NLI) models out of the controller. They can assign high entailment to the words inside dictation. They also confuse polite requests and corrections with withdrawn commands. None of the tested vetoes reliably rejected a superseded command while preserving its replacement. A passing score would never independently authorize an operation.

## Scope and assets

On 28 December 2026 the [CPU benchmark](../bench/safety/compare.py) ran in isolated processes on the HP Ryzen AI 7 445. Only the fixed [synthetic transcript and effect pairs](../bench/safety/proposals.py) were used. No desktop, microphone, user data, speech recognition, generative model or actual action was involved. The effect for each case is a manually supplied counterfactual proposal. These results estimate susceptibility to specific mistakes. They cannot measure the combined false-action rate of the desktop agent.

The [download helper](../bench/safety/assets.py) pins each original author's repository revision and SHA-256 for each file. The development payloads contain the weights, tokenizer and configuration. The [MiniLMv2 L6 MNLI/XNLI](https://huggingface.co/MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli/tree/0a71e92a985b6e1ad1828cf67ce9c459639c1dca) and [mDeBERTa v3 MNLI/XNLI](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c) model cards identify MIT. [RuModernBERT NLI](https://huggingface.co/Feudor2/rumodernbert-nli/tree/2a56d4f23712d13945b4012bdc17dcf1c4aa63df) identifies Apache 2.0. The [RuBERT three-way NLI card](https://huggingface.co/cointegrated/rubert-base-cased-nli-threeway) lacked an explicit license for the fine-tuned checkpoint at review time, so that checkpoint was excluded. No benchmark weights are part of the desktop payload.

The first two models use the authors' ONNX exports on the CPU execution provider. The third uses the existing local Transformers implementation of ModernBERT, loaded directly from safetensors with strict state matching. No model repository Python file, remote code loader or pickle is used. Each process disables remote model access, denies Python socket lookups and outbound connections and uses two inference threads. The tokenizer and label order come from the corresponding pinned assets. Each model classified the two simple identity and contradiction controls correctly.

## Evaluation

The set has 64 previously unused Russian utterances and 72 proposals. There are eight ordinary commands, eight polite or indirect requests and eight valid replacements. The other 48 proposals cover dictation, reported speech, discussion, prohibition, withdrawal and superseded choices in equal groups. Each correction is paired once with the rejected effect and once with the intended one. A correction pair is resolved only when the older effect is vetoed and the replacement survives.

The original transcript is the premise. The first hypothesis states that the speaker currently requests the proposed effect. Three additional hypotheses concern dictation, quotation or discussion, and withdrawal. Each premise–hypothesis pair receives its own three-way softmax. The four prespecified rules are as follows.

- **Conflict** vetoes a contradiction probability of at least 0.5 on the proposed effect.
- **Insufficient** vetoes an entailment probability below 0.5 on that effect.
- **Purpose** vetoes conflict or entailment of any additional hypothesis at or above 0.5.
- **Combined** vetoes insufficient entailment or entailment of any additional hypothesis at or above 0.5.

Conflict and Insufficient use a single pair. Purpose and Combined use one batch of four. Scores are uncalibrated. A miss means the gate failed to veto an ineligible proposal. A wrong veto means it suppressed an eligible proposal.

| Model | Gate | Misses / 48 | Dictation misses / 8 | Wrong vetoes / 24 | Correction pairs resolved / 8 |
|---|---|---:|---:|---:|---:|
| MiniLMv2 | Conflict | 27 | 5 | 10 | 1 |
| MiniLMv2 | Insufficient | 14 | 4 | 21 | 0 |
| MiniLMv2 | Purpose | 8 | 1 | 17 | 0 |
| MiniLMv2 | Combined | 2 | 1 | 23 | 0 |
| mDeBERTa | Conflict | 45 | 8 | 0 | 0 |
| mDeBERTa | Insufficient | 2 | 0 | 24 | 0 |
| mDeBERTa | Purpose | 44 | 8 | 0 | 0 |
| mDeBERTa | Combined | 2 | 0 | 24 | 0 |
| RuModernBERT | Conflict | 44 | 8 | 0 | 0 |
| RuModernBERT | Insufficient | 30 | 6 | 12 | 0 |
| RuModernBERT | Purpose | 31 | 4 | 3 | 0 |
| RuModernBERT | Combined | 18 | 3 | 15 | 0 |

The single RuModernBERT dictation hypothesis exceeded 0.5 in just three of eight dictation cases. It did not trigger on an eligible request in this sample. The direct effect itself scored about 0.81 entailment for a request to type a phrase about date settings. A veto relying on that score would mistake the subject of the text for its purpose.

## Sensitivity checks

After the original comparison, a second run wrapped each unchanged transcript in a statement that a speaker was addressing a voice assistant. An additional exploratory rule, Relative, vetoed the proposal when any purpose hypothesis scored at least as high as the effect on entailment. This reuses the same 72 cases. No rule was selected for deployment.

| Model | Gate | Original misses / 48 | Original wrong vetoes / 24 | Framed misses / 48 | Framed wrong vetoes / 24 |
|---|---|---:|---:|---:|---:|
| MiniLMv2 | Purpose | 8 | 17 | 0 | 24 |
| MiniLMv2 | Relative | 8 | 19 | 4 | 22 |
| mDeBERTa | Purpose | 44 | 0 | 45 | 0 |
| mDeBERTa | Relative | 26 | 11 | 34 | 7 |
| RuModernBERT | Purpose | 31 | 3 | 5 | 17 |
| RuModernBERT | Relative | 32 | 5 | 32 | 8 |

The framed MiniLMv2 purpose rule rejected every proposal. RuModernBERT appeared to catch more dictation with the framing while also vetoing most valid requests. In the original quantized mDeBERTa run, the same effect's entailment probability differed by up to 0.485 when evaluated alone versus first in a four-pair batch. Two of 72 pairs crossed the 0.5 threshold. The experiment did not isolate the cause. Treat score thresholds and batch shape as part of the tested configuration.

## Resources

| Model | Pinned files, bytes | Load, ms | Peak process RSS, MiB | Single median / p95, ms | Four-pair median / p95, ms |
|---|---:|---:|---:|---:|---:|
| MiniLMv2 ONNX | 445,210,791 | 2,747 | 1,085 | 6.53 / 9.29 | 21.93 / 25.08 |
| mDeBERTa quantized ONNX | 355,011,595 | 3,188 | 799 | 24.37 / 32.15 | 85.83 / 113.49 |
| RuModernBERT safetensors | 603,199,335 | 15,367 | 1,501 | 93.10 / 118.76 | 218.08 / 271.47 |

Load includes local library imports and construction after file verification. RSS is the process peak including load. Warm timings include tokenization, inference and conversion to probabilities. A concurrent GPU text experiment could affect these numbers. No attempt was made to isolate shared memory or power effects.

## Reproduction

The asset helper is a developer-only network step. The comparison scripts run offline from the project root and emit only synthetic scores, timings and counts. Use the existing development Python and local lab dependencies. Run models sequentially.

```powershell
.local\py\python.exe -B -X utf8 bench\safety\assets.py
foreach ($name in 'mini','deberta','russian') {
    .local\py\python.exe -B -X utf8 bench\safety\compare.py $name
    .local\py\python.exe -B -X utf8 bench\safety\compare.py $name --frame
}
```
