# Rent and modeled returns · V2

[Operating status and delivery](FINDINGS_EN.md)  ·  [Check-ins and density](FINDINGS_TRAFFIC_EN.md)  ·  [Gaps in review activity](FINDINGS_HAZARD_EN.md)  ·  [中文](FINDINGS_盈利口径.md)  ·  [Full report](report-en.docx)

## How much extra rent could density cover?

We retained the check-in density bands and selected 15,285 closed listings with known prices. Under the base assumptions, the two extreme groups have equal cumulative modeled returns when dense-area rent is 6.06 times sparse-area rent.

![How much extra rent could density cover?](charts/fig26_profit_breakeven.png)

| Group | Listings | Check-ins¹ | Months¹ | Net USD² |
| --- | ---: | ---: | ---: | ---: |
| D1 | 1,208 | 22 | 38.97 | -242,221 |
| D5 | 1,376 | 37 | 41.92 | -49,633 |
| D10 | 2,126 | 80 | 39.38 | +1,035,164 |

¹ Separate medians of counts and spans. ² Scenario with a USD 15 ticket adjusted for price tier, 70% contribution margin and USD 12,000 monthly fixed cost. Monthly rent starts at USD 8,000 and doubles in D10.

> The assumed 2,873 visits per check-in come from a reference break-even calculation. The span runs from first to last check-in. Each row describes a hypothetical venue. Actual sales, costs and business lifetimes are unobserved.

## How sensitive is the comparison?

We evaluated 3,168 parameter combinations. With a rent ratio of 3, D10 earns more in 54.73% of cases. At 4 times the rent, its share drops to 44.70%.

![How sensitive is the comparison?](charts/fig28_sensitivity_surface.png)

| Rent ratio | D10 earns more | Median gap, USD |
| --- | ---: | ---: |
| 2.0× | 72.54% | +461,204 |
| 3.0× | 54.73% | +146,198 |
| 4.0× | 44.70% | -168,808 |
| 6.0× | 31.82% | -798,821 |

Each rent ratio combines 11 visit multipliers, eight margins and six monthly fixed costs. The figure holds fixed costs at USD 12,000. The table uses all costs. Unequal observation spans leave a fixed-cost difference in the rent threshold.

> These shares depend on grid spacing and range. They cannot estimate the probability of profit. A site comparison would require measured visits, actual spending and rent quotes, plus coverage of open venues.

### Scenario arithmetic

V and M are separate medians of total check-ins and observed months. t is mean price tier and c is assumed visits per check-in. m denotes the contribution margin and F monthly non-rent fixed costs. Rent rises geometrically across bands j from 1 to 10, with a D10 to D1 ratio k.

`Net(j) = c × V(j) × 15 × [1 + 0.5 × (t(j) − 2)] × m − M(j) × [F + 8000 × k^((j−1)/9)]`

[Comparing the two populations](charts/fig27_survival_vs_profit.png) · [Fixed costs](charts/fig29_fixed_cost_irrelevance.png)

[Export checks](01_profile.md)
