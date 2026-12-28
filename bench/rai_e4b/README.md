# AMD Ryzen AI 1.9 Gemma 4 text lab

This is an isolated developer probe for the prepared Windows machine in
[the previous provider study](../../docs/rai.md). It never calls the
desktop agent or an actuator. The operator owns the models and accelerator
exclusively during measurement. Close the other test harness first.

Use the [AMD collection](https://huggingface.co/collections/amd/ryzen-ai-190-llm-npu)
and [official E4B revision](https://huggingface.co/amd/gemma-4-e4b-it-mobius-int4_rai_1.9.0_npu/tree/5fcdd87322d42559835f8ecca3e31ae311a262b4).
The [stock configuration](https://huggingface.co/amd/gemma-4-e4b-it-mobius-int4_rai_1.9.0_npu/blob/5fcdd87322d42559835f8ecca3e31ae311a262b4/genai_config.json)
uses a 4096-token NPU decoder and separate embedding, image and audio
graphs. Text input skips image and audio inputs. Keep all graphs intact.
The Gemma embedding table alone is around 14 GB on disk. A smaller
text-only E4B export with the same SDK and compiled state has not been
verified. The E2B control already exists from the earlier investigation.
Do not install an SDK, replace a driver, accept terms or change protection
settings if prerequisites are missing or an image is blocked.

## Stages

From the project root in PowerShell, check the pinned SDK subset,
workload and local control configuration without loading a model. After
the machine is available, run one instrumented text call with the E2B
positive control.

```powershell
$py = '.local/py/python.exe'
& $py -I -B -X utf8 bench/rai_e4b/measure.py --check
& $py -I -B -X utf8 bench/rai_e4b/measure.py --control
```

Stop on a failure. Require actual decoder provider events, sufficient
memory, a verified Job limit and no observed endpoint before acquiring
weights. Only the intake helper uses the network. The first call visits
the pinned public tree and reads small git blobs for identity checks.
LFS SHA-256 values come from the pinned listing. For ordinary git blobs
verify object IDs and precompute SHA-256 before the second transfer.
Inspect the volume and manifest digest before explicitly authorizing
the fetch. HTTPS redirects are restricted to Hugging Face origins.
No token, account, profile, cookies, git checkout or hub cache is used.

```powershell
& $py -I -B -X utf8 bench/rai_e4b/assets.py --inventory
# Enter the reviewed files.json digest in lowercase
$sha = '00275319003c515fa33e46032d206465df3ccf6e3f0897eb14668861aada777a'
& $py -I -B -X utf8 bench/rai_e4b/assets.py --fetch $sha
```

Assets stay under ignored `.local/rai-e4b`. The cap is 24 billion
model bytes with 16 billion bytes left on disk. The same command
resumes partial downloads by byte range. Check all sizes and SHA-256
values after transfer. Later, with the computer available, run offline.

```powershell
& $py -I -B -X utf8 bench/rai_e4b/measure.py --live $sha --reuse
```

The supervisor rechecks every asset and runs four sequential children
with independent process state. The first inspects external initializer
paths and bounds without loading tensor data. The second uses ORT
profiling to count provider-attributed Node events for the embedding and
decoder graphs. The third is a disposable worker terminated during its
first pending request, targeting 50 ms after input binding begins. Count
cancellation only if no token was reported. The final child measures
restart and completes the score without profiling. Rewind to zero
between unprimed queries to avoid repeated KV cache allocation, as in
the SDK's VLM benchmark. Cancellation measures
the cost of discarding a worker, with a new model required for recovery.
It does not demonstrate a reusable in-process context or Esc latency.

The optional fifth worker (`--reuse`) tests nonzero rewind in the same
stock model. AMD's local `vlm_benchmark.py` uses zero rewind.
`model_chat.py` demonstrates nonzero rewind for text models. VLM
support for a retained prefix needs independent verification. Prime
only the static prompt through its last non-space character. Verify its
tokenization against every complete prompt before appending, include
the rewind in latency, and check full input sequences after decoding.
Compare prompt and full token digests and raw answers against the
unprimed worker. Keep the unprimed observations even if this stage fails.

The supervisor reads the public [ordered workload](../engine/ordered.py)
as literals and preserves its instruction, 20 Russian requests, answer
prefix, 48-token ceiling and ordered labels. Compare complete JSON
arrays through the first closing bracket. No output repairs. There is
no schema-constrained decoder. Only the optional fifth child primes a
prefix. The
[earlier measurements](../../docs/desktop-engine.md) used different
quantization and prompt caching, so comparisons describe these concrete
paths only. Prompt rendering follows AMD's sample. TTFT spans formatting,
input setup, binding, prefill and first token. Total includes decoding.
No speech recognition, real action, goal verification or installed-host
latency is measured. The first call in each child has a fresh model.
OS cache and power states are uncontrolled.

## Limits and evidence

Each child waits for a private pipe signal before importing the SDK.
The parent assigns a kill-on-close Windows Job with one process and a
verified hard commit cap up to 8192 MiB. For E2B the dynamic cap
reserves 3072 MiB of initially available RAM and 4608 MiB of commit.
Refuse a cap below 4608 MiB, stop below 3072 MiB available RAM or
4096 MiB spare commit. For E4B reserve 3584 MiB RAM and 3840 MiB of
commit, refuse a cap below 6144 MiB and stop below 3328 MiB spare on
either metric. The E2B job peaked at 3441 MiB. E4B adds roughly
1416 MiB of decoder binary and 1375 MiB of constants. These are disk
sizes. Their sum with the E2B peak is a planning estimate, not a
memory guarantee. A Job commit cap cannot bound all
driver allocations or file-backed pages. Do not start concurrent work.

Each child has restricted environment variables, private scratch paths,
offline flags, OGA telemetry disabled and a Python audit hook rejecting
socket operations. The parent samples only that worker's TCP and UDP
endpoints and stops on a hit. This is observational coverage of native
code, with gaps between samples. No Windows network policies change.

Each run writes a fresh local report, process exit data, SDK diagnostics
and profile traces below the printed run path. Report CPU events as well
as RyzenAILight. PID-scoped Windows compute peaks can support attribution
but can miss short calls and do not alone identify an NPU. No power
measurements, model installation or deployment changes are included.

## E2B feasibility control on 28 December 2026

The original control ran before adding the paired token digest fields.
The first request returned the exact requested array in three tokens.
Startup through readiness took 25,042.5 ms, including 22,668.96 ms in
model and processor construction. Inference took 4,843 ms with 4,226.4 ms
to the first token. The decoder's first run took 4,008.53 ms and its
next two runs 224.42 and 42.15 ms. The embedding ran on CPU for 99
provider events. The decoder had 952 RyzenAILight and 251 CPU events.
The two compute counters peaked at 26.13% and 0%. PDH also returned an
error after reporting values, so treat its sampling as partial. No
endpoint was observed across 196 polls. Job limit and peak were 5,517
and 3,441 MiB. Sampled RSS peaked at 3,016 MiB. Available RAM and
commit stayed at or above 8,827 and 6,594 MiB. The process exited 0.
This confirms only a single profiled call. The original local report
`run-vjw7k3xt/report.json` has SHA-256
`79bd9925e12aa088f260fd38d02a0d1383cae80c3fa2697647bffae66d0af055`.
