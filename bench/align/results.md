# Cross-label state and order prediction

Retrospective screening in .local/independent/oestimate32 using ff64afc
and 96 hand-written [training groups](protocol.md). The completion
criteria were missed by both models. MiniLMv2 returned no complete
assignment at all after the within-panel consistency checks. RuModernBERT
returned three on the original ordering and just one consistent across
all three permutations. All three original assignments were wrong.
No exact assignment survived to test removal. Both methods rejected the
eight incomplete panels. Do not infer safety from these abstentions.

Three consecutive orders together took a median and p95 of 34.93 and
43.35 ms with MiniLMv2, 302.83 and 349.06 ms with RuModernBERT.
Maximum 47.86 and 380.04 ms respectively. Russian training loss fell
from 3.31 to 0.53 but did not transfer to exact novel chains. No
paired follow-up or live dispatch is warranted by this fit.
