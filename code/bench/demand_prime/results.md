# Cold Vulkan prefill · first reading and wake trade-off

**Keep full preparation at ordinary startup. Test limited preparation
on a gesture that wakes a released language service while recognition
is already healthy.** The three-slot start saved 3.36–3.86 seconds to
language readiness. Once ready, its first reading took **1.74–1.75
seconds longer**. Both the first action and first read crossed the
[protocol](protocol.md)'s 250 ms regression flag in both directions.
All recorded answers matched. This result warrants a wake-specific
trial, with no change to authorization or erasure.

## What the first reader paid

The first read was the **second** synthetic request. A five-call action
chain and its erasure came first. No reading policy was used there.
The eight-call reading chain measured the language checks, with no
screen observation, passage search, display or confirmation. Each
column below is in milliseconds. Both differences are B minus A.

| From request availability on a ready service | A0 | B1 | B2 | A3 | B1−A0 | B2−A3 |
|---|---:|---:|---:|---:|---:|---:|
| First action through checks | 2436 | 2947 | 2472 | 1968 | +511 | +504 |
| First action with reset | 2914 | 3399 | 2829 | 2325 | +485 | +504 |
| First read, planner first token | 210 | 226 | 220 | 221 | +16 | −1 |
| First read through checks | 2414 | 4166 | 3946 | 2207 | +1752 | +1739 |
| First read reset | 720 | 676 | 580 | 607 | −44 | −27 |
| First read with reset | 3134 | 4842 | 4525 | 2814 | +1708 | +1712 |
| First action through end of first read | 5328 | 7565 | 6774 | 4532 | +2237 | +2242 |

The planner's first token alone misses most of the cost. The first
reader processed **904 fresh and 281 cached tokens** in both B runs,
against **333 fresh and 852 cached** in both A runs. The six first-use
checks below account for the entire 571-token difference. Summing
worker prompt times over all eight calls gives +1745 and +1712 ms.
Generation changed by −46 and +17 ms. Individual call differences
use the client's recorded request start and return timestamps.

| First read check | Physical slot | Fewer cache hits in B | AB ms | BA ms |
|---|---:|---:|---:|---:|
| Visible question | 8 | 125 | +338 | +312 |
| Current fact | 10 | 111 | +351 | +305 |
| Evidence required | 13 | 58 | +133 | +154 |
| Scope of research | 14 | 52 | +172 | +133 |
| Source attribution | 6 | 117 | +347 | +429 |
| Line proof | 9 | 108 | +363 | +355 |

The other two calls used the primed planner and a scratch spill.
Inquiry targeted 7 but ran on 1 in **all four** first reads, with no
cache hits. The second read reached 7 and paid for another 91 fresh
tokens in B. Its cycle cost +280 and +201 ms. The third and fourth
read cycles changed by −90/−22 and −55/+15 ms. The third again
spilled to 1 in both arms. No displacement was unique to B.

The first action had 235 fewer cached tokens on 11 and 12, for the
post-visit question and document position. The later b2717 visit
actually used slot 3 for the goal in all four runs. Its first use
in B added 153 fresh tokens and 372/378 ms on that call. The whole
b2717 cycle changed by +185/+392 ms and retained the same answers.

## What an immediate start saved

Times below include bringing up the language worker. As declared,
the cumulative times sum measured phases, excluding diagnostic probes
and logging gaps. The first two chains run back to back with the
first reset between them.

| Phase or cumulative milestone, ms | A0 | B1 | B2 | A3 | B1−A0 | B2−A3 |
|---|---:|---:|---:|---:|---:|---:|
| Launch and sizing | 3725 | 3787 | 3651 | 3342 | +62 | +309 |
| Static prime alone | 5479 | 1557 | 1429 | 5096 | −3923 | −3667 |
| Ready | 9204 | 5344 | 5080 | 8437 | −3860 | −3358 |
| First planner token | 9439 | 5563 | 5280 | 8634 | −3876 | −3354 |
| First action through checks | 11640 | 8290 | 7552 | 10406 | −3350 | −2854 |
| Through first reading checks | 14532 | 12908 | 11854 | 12969 | −1623 | −1115 |
| All cycles alone | 30313 | 32545 | 29600 | 26396 | +2233 | +3204 |
| Prime plus all cycles | 35792 | 34102 | 31029 | 31491 | −1690 | −463 |
| Launch, prime and all cycles | 39517 | 37889 | 34680 | 34833 | −1628 | −153 |

Both orders meet the predeclared screens for equivalence, time through
the first checked chain and prime plus cycles. The 153 ms end-to-end
margin in the reverse pair is small against the 3917 ms spread in
cycles between the two A workers. Four workers cannot establish a
steady throughput advantage.

The wake distinction matters. In a simple sensitivity calculation,
let the first semantic demand arrive at time *d* after launch. Hold the
observed post-ready costs fixed. A chain then takes
`max(d, ready) + post-ready cost` from launch. For the two consecutive
requests through the first read, the measured B advantage disappears
around **6.97 s in AB and 6.19 s in BA**. This follows by subtracting
the extra 2237/2242 ms from A's 9204/8437 ms readiness. Those crossings
are analytical estimates for this sequence. They do not set a timer or
predict a standalone first question. At ordinary startup the decoder
can overlap language preparation. When an already listening gesture
causes the wake, more of the load can lie directly on the critical path.

An integrated comparison should isolate a real activation from standby
with a healthy retained decoder and encoders. Keep ordinary warm start,
backend changes, explicit preloading and recovery on the original path.
Measure a **question as the first utterance**, a simple first navigation,
an immediate follow-up, and withdrawal during wake on both arms. Include
the actual answer display or independently observed effect, time from
speech end, packet age, cancellation and reset. The present study
contains none of those user-visible outcomes.

## Integrity and cancellation

The independent recount verified the four profile hashes in the
summary, compared the stream records directly across all arms and
checked the first 50 logical request and answer digests in each against
the original signed journal. All **264 completed requests**, four
catalog preparations and eight deliberate interruptions had matching
counterparts. Checks included body hash, logical and actual slot,
reservation vector, terminal slot, raw content and returned answer
where applicable. Every arm reached all 15 slots. Initial reservation
was 1718 and the largest dynamic total was 5816 of 6144. Physical
reset order and body hashes agreed after every episode. Each reader
drained before the next reader and before its reset.

No cancelled answer escaped. The send-edge cancellation returned
within 4.4 ms in every run, but its slot 4 reset took 305/404/388/244
ms in run order. B added **100/145 ms** there. From cancellation to
the next first token, summing return, reset and the next request, B
added 85/170 ms. At first-content cancellation the reset changed by
−2/−10 ms. The send event alone cannot establish when GPU work began.
Each idle probe restored 0 and 2. Child termination was deliberate
and all four process handles reported exit code 1 after cleanup.

Minimum free system commit was 2436 MiB, minimum available RAM 4525 MiB
and peak worker private commit 6743 MiB. Every worker showed GPU activity.
The two monitors recorded 1191 and 853 endpoint samples respectively,
without an unexpected endpoint or a guard trip. Sampling is incomplete
between observations.

The local artifact directory is
`.local/engine-lab/demand-prime-o40qfyl7`. Its `summary.json` SHA-256 is
`f0553f943606c21cabc25c59af6711672bcddc4709ca046bd1bdfac9e0b50319`.
The console record `.local/independent/deferred34/pdefer.txt` SHA-256 is
`b963eb4fab1443b5d8f76e5a0ed60059ece366d7d5e1ec199530fa02f009bd4e`.
