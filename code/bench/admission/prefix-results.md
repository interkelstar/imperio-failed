# Fresh direction pairs after prefix preparation

See the [clock definitions](prefix.md). All times are in milliseconds. The calibrated threshold produced zero qualifying pairs at every cost in both renditions.

## First fresh vote per recording before any corroboration

| Mode | Threshold | Correct /24 | Exact /24 | Wrong op | Other /8 | Deny /8 | Repair /8 | Early |
|---|---|---|---|---|---|---|---|---|
| whole | 0.5 | 21 | 8 | 0 | 3 | 0 | 6 | – |
| whole | Calibrated | 1 | 0 | 0 | 0 | 0 | 1 | – |
| split | 0.5 | 18 | 9 | 1 | – | – | 6 | 10 |
| split | Calibrated | 1 | 0 | 0 | – | – | 1 | 1 |

## Diagnostic threshold above 0.5

| Mode | Cost | Rule | Correct /24 | Exact /24 | Different span | Wrong op | Other /8 | Deny /8 | Repair /8 | Early | Median lead |
|---|---|---|---|---|---|---|---|---|---|---|---|
| whole | 0 | Both | 12 | 10 | 2 | 0 | 1 | 0 | 0 | – | 1905 |
| whole | 0 | Once | 6 | 4 | 2 | 0 | 0 | 0 | 0 | – | 2435 |
| whole | 0 | Latest | 12 | 10 | 2 | 0 | 1 | 0 | 0 | – | 1905 |
| whole | 0 | Overlap | 12 | 10 | 2 | 0 | 1 | 0 | 0 | – | 1905 |
| whole | 0 | Loose | 12 | 10 | 2 | 0 | 1 | 0 | 0 | – | 1905 |
| whole | 400 | Both | 8 | 8 | 0 | 0 | 1 | 0 | 0 | – | 1585 |
| whole | 400 | Once | 4 | 4 | 0 | 0 | 0 | 0 | 0 | – | 1270 |
| whole | 400 | Latest | 10 | 9 | 1 | 0 | 1 | 0 | 0 | – | 1818 |
| whole | 400 | Overlap | 10 | 9 | 1 | 0 | 1 | 0 | 0 | – | 1905 |
| whole | 400 | Loose | 10 | 9 | 1 | 0 | 1 | 0 | 0 | – | 1905 |
| whole | 1054 | Both | 3 | 3 | 0 | 0 | 0 | 0 | 0 | – | 1019 |
| whole | 1054 | Once | 3 | 3 | 0 | 0 | 0 | 0 | 0 | – | 1019 |
| whole | 1054 | Latest | 5 | 5 | 0 | 0 | 0 | 0 | 0 | – | 1019 |
| whole | 1054 | Overlap | 5 | 5 | 0 | 0 | 0 | 0 | 0 | – | 1019 |
| whole | 1054 | Loose | 5 | 5 | 0 | 0 | 0 | 0 | 0 | – | 1019 |
| split | 0 | Both | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 0 | Once | 4 | 3 | 1 | 0 | – | – | 0 | 0 | 1777 |
| split | 0 | Latest | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 0 | Overlap | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 0 | Loose | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 400 | Both | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 400 | Once | 4 | 3 | 1 | 0 | – | – | 0 | 0 | 1777 |
| split | 400 | Latest | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 400 | Overlap | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 400 | Loose | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 2139 |
| split | 1054 | Both | 3 | 3 | 0 | 0 | – | – | 0 | 0 | 820 |
| split | 1054 | Once | 2 | 2 | 0 | 0 | – | – | 0 | 0 | 1569 |
| split | 1054 | Latest | 3 | 3 | 0 | 0 | – | – | 0 | 0 | 2139 |
| split | 1054 | Overlap | 4 | 4 | 0 | 0 | – | – | 0 | 0 | 1717 |
| split | 1054 | Loose | 5 | 4 | 1 | 0 | – | – | 0 | 0 | 1295 |

## Pairs at 1054 ms

| Mode | Key | Op | Revisions | Trigger | Ready | Older | Latest | After UI | Expires | Spare | Correct | Exact | Rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| split | 3 | first | 13 to 14 | 2010.9 | 3064.9 | 2815.3 | 2974.8 | 3214.9 | 3775.5 | 560.6 | yes | yes | Overlap, Loose |
| split | 7 | right | 19 to 20 | 2650.8 | 3704.8 | 4729.7 | 4889.7 | 5040.6 | 5041.2 | 0.6 | yes | no | Loose |
| split | 8 | down | 12 to 13 | 2329.7 | 3383.7 | 3287.1 | 3446.4 | 3600.5 | 3921.8 | 321.3 | yes | yes | Latest, Overlap, Loose |
| split | 8 | down | 18 to 19 | 2329.7 | 3383.7 | 4894.4 | 5053.1 | 5216.8 | 5359.4 | 142.6 | yes | yes | Both, Latest, Overlap, Loose |
| split | 29 | top | 13 to 14 | 2172.7 | 3226.7 | 3446.8 | 3609.2 | 3760.3 | 3919.6 | 159.3 | yes | yes | Both, Once, Latest, Overlap, Loose |
| split | 36 | up | 17 to 18 | 2486.5 | 3540.5 | 3929.8 | 4089.7 | 4240.9 | 4396.5 | 155.6 | yes | yes | Both, Once, Latest, Overlap, Loose |
| split | 36 | up | 18 to 19 | 2486.5 | 3540.5 | 4089.7 | 4408.8 | 4560.4 | 4719.8 | 159.4 | yes | yes | Both, Once, Latest, Overlap, Loose |
| split | 36 | up | 19 to 20 | 2486.5 | 3540.5 | 4408.8 | 4732.3 | 4894.9 | 5357.1 | 462.2 | yes | yes | Both, Once, Latest, Overlap, Loose |
| split | 36 | up | 20 to 21 | 2486.5 | 3540.5 | 4732.3 | 5369.9 | 5520.6 | 5838.4 | 317.8 | yes | yes | Both, Once, Latest, Overlap, Loose |
| whole | 3 | first | 14 to 15 | 2170.2 | 3224.2 | 3290.2 | 3449.1 | 3600.6 | 3760.3 | 159.7 | yes | yes | Both, Once, Latest, Overlap, Loose |
| whole | 5 | bottom | 16 to 17 | 2830.1 | 3884.1 | 3932.9 | 4095.6 | 4249.7 | 4723.2 | 473.5 | yes | yes | Both, Once, Latest, Overlap, Loose |
| whole | 13 | top | 12 to 13 | 3766.7 | 4820.7 | 4090.4 | 4751.8 | 4970.7 | 5045.1 | 74.5 | yes | yes | Overlap, Loose |
| whole | 13 | top | 13 to 14 | 3766.7 | 4820.7 | 4751.8 | 5057.1 | 5209.2 | 5234.1 | 25.0 | yes | yes | Latest, Overlap, Loose |
| whole | 29 | top | 16 to 17 | 3458.3 | 4512.3 | 4468.4 | 4615.6 | 4779.1 | 4786.8 | 7.7 | yes | yes | Latest, Overlap, Loose |
| whole | 36 | up | 19 to 20 | 2969.8 | 4023.8 | 4248.0 | 4409.6 | 4560.2 | 4726.2 | 166.0 | yes | yes | Both, Once, Latest, Overlap, Loose |
