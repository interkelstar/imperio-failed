# Official Windows Vulkan build with a publisher signature

## Decision on 28 December 2026

**b13219 is a candidate for an isolated compatibility trial.** It is a
single signed Windows x64 application with a foreground server subcommand.
The newer b13719 has a valid signature too, but its normal local-model
command uses a separate service. Keep that version out of this experiment.
No Windows protections, system files, profiles, installed applications or
device settings were changed. This review did not execute either artifact,
the upstream installer, probes, utilities or any model.

## Provenance

The [installer project](https://github.com/ggml-org/llama-install.sh)
had [no GitHub releases](https://github.com/ggml-org/llama-install.sh/releases).
Its [Windows installer source](https://github.com/ggml-org/llama-install.sh/blob/c3bc32fabc070645cf335b9cb2ecad1e120d9280/install.ps1#L91-L121)
selects artifacts in the ggml-org/install.sh bucket. On this date
[latest](https://huggingface.co/buckets/ggml-org/install.sh/resolve/latest)
returned b13719. The [bucket listing](https://huggingface.co/api/buckets/ggml-org/install.sh/tree?recursive=false&limit=1000)
had b13004, b13112, b13219, b13499 and b13719 in the b13 series.
A direct b13368 directory lookup was empty. These builds differ from
the [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases).
The GitHub API reported v1.2.0 as stable and b13762 as the newest
pre-release at the time checked. No inference about their Windows
signatures follows from a signed source commit or release attestation.

The [12 December release workflow](https://github.com/ggml-org/llama-install.sh/actions/runs/48979237522)
at 932f32e1b66ef2ca893923308dd5dbfc4bc26d97 includes the
[Windows Vulkan ylkkk target](https://github.com/ggml-org/llama-install.sh/blob/932f32e1b66ef2ca893923308dd5dbfc4bc26d97/.github/workflows/release.yml#L535-L550).
For both downloads I selected the same [x86_64_v3 preset](https://github.com/ggml-org/llama-install.sh/blob/932f32e1b66ef2ca893923308dd5dbfc4bc26d97/PRESETS.md#L32)
without running hardware probes. This preset requires AVX2, BMI2, F16C
and FMA. The [build config](https://github.com/ggml-org/llama-install.sh/blob/932f32e1b66ef2ca893923308dd5dbfc4bc26d97/CMakeLists.txt#L56-L80)
disables shared libraries and OpenMP, builds the server and app and
enables BoringSSL. The [packaging step](https://github.com/ggml-org/llama-install.sh/blob/932f32e1b66ef2ca893923308dd5dbfc4bc26d97/CMakeLists.txt#L155-L177)
calls the signing script before Zstandard compression. Signature status
below was measured on each decompressed PE.

## Observations on this laptop

Only the two official compressed application files were downloaded
into the ignored `.local/signed-runtime` directory. PowerShell's built-in
.NET ZstandardStream decompressed each into a new file. The compressed
lengths agree with the bucket metadata. Xet identifiers below are
upstream object identifiers. SHA-256 values were independently computed
with Get-FileHash. Get-AuthenticodeSignature reported **Valid** and
**Authenticode** on both applications, with Hugging Face as signer and
Microsoft Public RSA Time Stamping Authority as timestamp signer.

| Observed | [b13219 artifact](https://huggingface.co/buckets/ggml-org/install.sh/resolve/b13219/x86_64/windows/vulkan/ylkkk/llama-app.exe.zst) | [b13719 artifact](https://huggingface.co/buckets/ggml-org/install.sh/resolve/b13719/x86_64/windows/vulkan/ylkkk/llama-app.exe.zst) |
|---|---|---|
| Local PE file | llama-b13219.exe | llama-app.exe |
| [First metadata](https://huggingface.co/api/buckets/ggml-org/install.sh/tree/b13219/x86_64/windows/vulkan/ylkkk) and [second metadata](https://huggingface.co/api/buckets/ggml-org/install.sh/tree/b13719/x86_64/windows/vulkan/ylkkk), bytes | 13,920,224 | 10,736,160 |
| Xet | `36dda3faac0978363e29784741e24308abee06485356e5483553cee775f1bcfa` | `73eeea0b6925c3ecb116d7466d675240a64cb7a664799b7bcc2a8b373353b10a` |
| Archive SHA-256 | `e514e9b4f427f774b4428d6890b10889309b94586a6ceb71875865248e8c1801` | `d272f10b7e75b6e59ae98eb85ec9ad4e7c0e460339d7563e2cf71847a4c75a13` |
| PE bytes | 56,293,568 | 28,798,656 |
| PE SHA-256 | `4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f` | `67b477e9aa2fe569da55d566b046e0ed944178c0c3057130aa7995f4b1dd47e2` |
| Signer thumbprint | `53E9BB61CF253E6BF218480852B5ADD2FA288006` | `3C36FB3A0B09BB383A8642B05C28B3B7EB902142` |
| Microsoft ID Verified issuer | CS AOC CA 04 | CS EOC CA 04 |
| Embedded build prefix | [e3473aa5c](https://github.com/ggml-org/llama.cpp/commit/e3473aa5c01f53482aaa1bb5174e26673faf2ccf) | [525dba565](https://github.com/ggml-org/llama.cpp/commit/525dba5653262812d0a607e9ef1d81a9c74a2fee) |

The b13219 Git tag lookup returned 404. The embedded prefix resolved
to the linked upstream commit. This checks consistency, without claiming
a bit-for-bit reproducible build. In the existing b13368 development
payload the corresponding separate ggml-vulkan.dll and llama-server.exe
both returned NotSigned. Their SHA-256 digests were respectively
`9eed4cc83f20c1d04f8085b8a2fb0aa6f33ab3eec24de43b8a4f1efbacbdc3fd`
and `489ac235aecb3e3778bc2d42dec27d9eb06079cffbd9471a3d20dc97dd68fae2`.

## Serving local weights

* In [b13219 dispatch](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/app/llama.cpp#L66-L70),
  `serve` calls the server directly. Updating and downloading are separate
  commands. Use only a fixed argument list starting with `serve` and the
  existing explicit local model and private endpoint options. A local
  path selects the [single-model role](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server.cpp#L118-L127).
  The [17 December service change](https://github.com/ggml-org/llama.cpp/pull/34350)
  is visible in [b13499](https://github.com/ggml-org/llama.cpp/blob/79513e8fbb9d1d668b5d5f085789576aa077b061/app/llama.cpp#L74)
  and [b13719](https://github.com/ggml-org/llama.cpp/blob/525dba5653262812d0a607e9ef1d81a9c74a2fee/app/service.cpp#L571-L589).
  In b13719 the ordinary `serve --model` path uses service management,
  which conflicts with the application's lifetime and listener ownership.
* The 28 distinct long options used in the [0.2.24 engine](../../src/desk_engine.py)
  occurred as complete printable strings in each PE and as options in
  the [b13219 parser](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/common/arg.cpp).
  These include the per-slot KV limit, unified cache, idle cache switch,
  full sliding attention, CPU fallback, Vulkan placement and UI and tool
  controls. The parser accepts [LLAMA_API_KEY](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/common/arg.cpp#L3560-L3569).
  The [routes](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server.cpp#L197-L232)
  include /health, /v1/models, /completion and /apply-template.
  [Authentication](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/tools/server/server-http.cpp#L337-L389)
  exempts health and UI assets. Keep the negative /v1/models check.
* No mandatory update check was identified in this foreground path.
  Keep the private environment allowlist. With local weights, no Hub or
  Docker references and [offline mode](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/common/arg.cpp#L714-L728)
  the download task runner is skipped. [Connect and the service socket](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/common/common.h#L674-L735)
  default to disabled. [Disable agent tools and the UI](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/common/arg.cpp#L3494-L3525).
  These are source findings. They do not prove network isolation.

Before shipping, verify actual admission under the existing Windows
policy, installed process ownership, local-only traffic, physical GPU
placement, initial and reset slots, answer and action parity, shutdown
and the [bundled notices](https://github.com/ggml-org/llama.cpp/blob/e3473aa5c01f53482aaa1bb5174e26673faf2ccf/app/CMakeLists.txt#L21-L30).
A valid signature does not establish those properties.
