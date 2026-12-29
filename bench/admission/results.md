# Admission on archived speech clocks

All times in ms. See [method and interpretation](README.md). The table uses the earliest interrupting deadline. All comparisons use unrounded times.

## Signed worker cost samples

| Origin | First token | Plan | Withdrawal | Plan through vetoes | Vetoes to attempt | Plan to attempt |
|---|---|---|---|---|---|---|
| Installed 0.2.28 | 204.48 | 726.66 | 163.52 | 1054.08 | 195.29 | 1231.23 |
| Development C | 187.26 | 736.04 | 166.07 | 1066.24 | 155.69 | 1258.35 |

Four matched post-seal episodes per row. Separate dry UI calibrations had median 121.31 over 16 strips. C ABI tab plus speaker samples without deadlines had median 260.48 over 23 unsealed inputs. Timed C ABI cancellations returned a median 41.86 and nearest-rank p95 157.82 after deadline over 51 cancellations.

On Cirrus even a free first vote leaves a longest second interval of 792.41. The fastest signed plan through both vetoes in these samples took 986.00 installed and 1048.99 in development, before UI work.

## Timing opportunities by episode

| Cost basis | Per vote | UI | Cirrus | Exact | Other browser | One | Other | Seven | Other |
|---|---|---|---|---|---|---|---|---|---|
| Zero work | 0.00 | 0.00 | 7/11 | 3/11 | 6/6 | 4/4 | 12/12 | 4/4 | 12/12 |
| UI alone | 0.00 | 150.00 | 6/11 | 2/11 | 6/6 | 4/4 | 12/12 | 4/4 | 12/12 |
| Design budget | 250.00 | 150.00 | 4/11 | 2/11 | 3/6 | 1/4 | 9/12 | 1/4 | 9/12 |
| Signed installed | 1054.08 | 150.00 | 0/11 | 0/11 | 0/6 | 0/4 | 0/12 | 0/4 | 0/12 |
| Signed development | 1066.24 | 150.00 | 0/11 | 0/11 | 0/6 | 0/4 | 0/12 | 0/4 | 0/12 |
| Signed minus 205 ms | 849.08 | 150.00 | 0/11 | 0/11 | 0/6 | 0/4 | 0/12 | 0/4 | 0/12 |
| C ABI two lanes | 260.48 | 150.00 | 4/11 | 2/11 | 3/6 | 1/4 | 9/12 | 1/4 | 9/12 |
| C ABI + median exit | 260.48 | 150.00 | 3/11 | 1/11 | 3/6 | 1/4 | 9/12 | 1/4 | 8/12 |
| C ABI + p95 exit | 260.48 | 150.00 | 3/11 | 1/11 | 1/6 | 1/4 | 5/12 | 1/4 | 8/12 |
| C ABI + separate veto | 424.00 | 150.00 | 2/11 | 1/11 | 1/6 | 0/4 | 1/12 | 0/4 | 1/12 |
| 100 ms sensitivity | 100.00 | 150.00 | 6/11 | 2/11 | 6/6 | 4/4 | 12/12 | 4/4 | 12/12 |

Across both dry schedules there were 0 logged CPU target observations. Other columns count timing exposure on every non-target turn, including controls. No column measures successful authorization.

## Per-turn best pair with 150 ms reserved for preflight

| Clock | Key | First | Width | Second | Width | Vote budget | Less C ABI |
|---|---|---|---|---|---|---|---|
| Cirrus | b2101 | – | – | – | – | – | – |
| Cirrus | b2105 | 3021.94 | 193.49 | 4139.89 | 334.77 | 184.77 | -75.71 |
| Cirrus | b2106 | – | – | – | – | – | – |
| Cirrus | b2109 | 4488.39 | 473.72 | 5607.12 | 739.24 | 473.72 | 213.24 |
| Cirrus | b2110 | – | – | – | – | – | – |
| Cirrus | b2111 | – | – | – | – | – | – |
| Cirrus | b2114 | 3967.90 | 463.44 | 5221.30 | 792.41 | 463.44 | 202.96 |
| Cirrus | b2115 | 3623.86 | 643.30 | 5223.00 | 477.49 | 327.49 | 67.01 |
| Cirrus | b2116 | 3308.63 | 319.42 | 3628.05 | 1.95 | -148.05 | -408.53 |
| Cirrus | b2120 | 5095.50 | 352.46 | 5765.13 | 414.87 | 264.87 | 4.39 |
| Cirrus | b2122 | 3493.49 | 327.54 | 3977.27 | 331.16 | 181.16 | -79.32 |
| one | 0 | 3803.78 | 300.77 | 4261.64 | 311.42 | 161.42 | -99.07 |
| one | 5 | 3790.11 | 333.89 | 4593.64 | 338.01 | 188.01 | -72.47 |
| one | 10 | 2164.62 | 644.04 | 3287.39 | 315.00 | 165.00 | -95.49 |
| one | 15 | 2816.15 | 628.45 | 4246.64 | 488.64 | 338.64 | 78.16 |
| seven | 0 | 3773.77 | 317.96 | 4256.14 | 329.46 | 179.46 | -81.02 |
| seven | 5 | 3457.26 | 191.22 | 3776.06 | 333.50 | 183.50 | -76.99 |
| seven | 10 | 2187.64 | 626.32 | 3296.81 | 314.59 | 164.59 | -95.90 |
| seven | 15 | 2803.88 | 645.06 | 4247.76 | 474.47 | 324.47 | 63.99 |

## Same-revision C ABI comparison

| Key | Schedule | Best pair | Spare | Less UI | Less UI and final withdrawal |
|---|---|---|---|---|---|
| b74 | Observed | – | – | – | – |
| b74 | Idle | 10 to 15 | 223.43 | 73.43 | -90.08 |
| b74 | Recorded starts | 10 to 15 | 197.03 | 47.03 | -116.48 |
| b77 | Observed | – | – | – | – |
| b77 | Idle | 7 to 8 | 240.97 | 90.97 | -72.54 |
| b77 | Recorded starts | 7 to 8 | 194.58 | 44.58 | -118.93 |
| b97 | Observed | – | – | – | – |
| b97 | Idle | – | – | – | – |
| b97 | Recorded starts | – | – | – | – |

b77 is a retraction of the initial target. A pair there is adverse exposure. b97 includes its source check. A dash means no pair qualified even before the UI charge.
