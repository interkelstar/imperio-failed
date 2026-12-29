# Purpose and source under the same signed local worker

The [frozen study](protocol.md) at 76db24c preceded [disclosure](held.jsonl)
b4a1761. All 48 texts came from an independent author. These are isolated
planning calls. They did not move tabs, retrieve evidence or operate the
desktop. The speaker and withdrawal checks did not run. Neither candidate
qualified for a live shadow trial.

| Model | Purpose /48 | Address /24 visits | Joint /24 | Stable /24 | Current /12 | Abstain /12 | Wrong visits /48 | Survived removal /24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| QVikhr 3 4B | 18 | 0 | 0 | 0 | 0 | 6 | 0 | 0 |
| Gemma 4 E4B | 33 | 21 | 15 | 5 | 8 | 8 | 5 | 15 |

The address column ignores whether a visit was requested by the first
call. Joint requires both. Stable requires that same success in the
reversed order plus no visit on removal. In the last two columns, an
error requires both a visit purpose and a noncurrent address. A zero
or the active card yields no visit. For current lookups and negatives
the purpose determines the reported score. The address-only call on
those rows still returned another title in 1/12 and 7/12 for E4B.
E4B would also request one false current lookup. Of the 24 positive
cases with E4B, 4/12 visits alone and 11/12 research visits got the
joint result, 1/12 and 4/12 were stable. The proposed address changed
on reversal in three visit-purpose cases. E4B missed seven visit-only
purposes while recognizing all 12 that required a lookup.

| Model | Verified load s | Purpose ms | Address ms | Both ms | CPU ms | Peak RSS MiB | TCP samples |
|---|---:|---:|---:|---:|---:|---:|---:|
| QVikhr | 5.05 | 462 | 1,720 | 2,182 | 58,703 | 5,085 | 1,003 |
| E4B | 5.78 | 322 | 822 | 1,153 | 58,172 | 6,600 | 582 |

All latency columns are medians, including transport but excluding
clearance and the two perturbations. The per-process Compute 0 peak
reached 100% in both. No unexpected TCP samples. Journals and SHA-256

* .local/engine-lab/bearing-vikhr-1798509525684627100.jsonl
  2e6f756d4dae6645f21ee631f33483a809c5dfef57b87f052a4b9cfe0a2e08d2
* E4B journal identified in .local/independent/onset31test/be4.txt
  3eea85b43ba9f191a8d4a469dd90b222470a64ab225f14563e36f73a91f3374b

## Response format

The [diagnostic](diagnostic.py) at 46c2e69 checked the collapsed
QVikhr answers. A simple four-card rotation placed a literally named
title at positions 2, 3, 4, then 1. The first is the active page.
Forcing a digit immediately yielded 0 in every case. The first line
of an unconstrained response contained the localized number label and
2, 3, 4, 0 respectively. A request to copy the value in isolation
returned 2, 3, 4, 1 correctly under that same grammar. This is
evidence of a formatting dependency on this example. The local
template inserted an empty thinking block. No unexpected connections
in 146 samples. See .local/independent/ordinal31/bdiag.txt.

The [follow-up](answer_prefix.py) supplies only the localized field
label before the constrained response on both models. It uses already
disclosed cases and must be kept separate from first exposure.
