# Two speech checks on growing Russian utterances

**The two checks alone exceed most of the available time.** On
installed 0.2.31 the signed Vulkan service at 08cad71's [measurement
protocol](README.md) took 309.09 ms minimum, 342.42 ms median and
381.24 ms p95, across 836 actual pairs of calls. Each pair uses a
single revision of the text. The model sees consecutive revisions
with ordinary caching within each recording. No planning cost, UIA
work, model overlap, actuation or visible effect was measured.

| Witnesses, 150 ms in reserve | Service charged | Whole positive / tabs / controls | Split positive / tabs / controls |
|---|---|---:|---:|
| Any earlier clean | Last | 8 / 5 / 3 | 13 / 7 / 5 |
| Any earlier clean | Both | 4 / 3 / 1 | 4 / 0 / 0 |
| Both cover the full first part | Last | 0 / 0 / 0 | 1 / 0 / 0 |
| Both cover the full first part | Both | 0 / 0 / 0 | 1 / 0 / 0 |
| Adjacent, both cover it | Either accounting | 0 / 0 / 0 | 1 / 0 / 0 |

Counts after both vetoes. A tab is included in positives, controls
are unintended opportunities. The one full-part opportunity in split
speech is a scroll. The more generous rows count possible timing
even with incomplete earlier information. They admit controls.
Do not train a new head on top of this pair or use an old fragment
to authorize the live revision. This budget does not establish a
lower bound for a different model or a different architecture.

## Execution

* .local/independent/grow34/fbs.txt. Smoke on the first 32 inputs
  passed, 357.57 ms median.
* .local/independent/grow34full/fball.txt. The first long attempt
  stopped at 155.55 s after 34 full episodes. Available commit fell
  to 2,025 MiB below the 2,048 MiB guard while other development
  commands were active. The worker shut down. No partial score.
* .local/independent/grow34second/fball.txt. Fresh run from zero
  with the same guard, without concurrent development loads. Startup
  08:27:12, exit 0 at 08:32:30 on 29 December 2026. Worker 316.86 s,
  1,933 process samples, 6,721 MiB peak private, 4,400 MiB minimum
  available RAM, 2,440 MiB minimum commit headroom. Clean exit.
  No external endpoint sampled. SHA-256 80de99adf2ba750db2b367a01722ea468299aeafa029d281d297fd29bd6f4fbb.
