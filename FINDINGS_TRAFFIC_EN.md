# Check-ins and density · V2

[Operating status and delivery](FINDINGS_EN.md)  ·  [Rent and modeled returns](FINDINGS_PROFIT_EN.md)  ·  [Gaps in review activity](FINDINGS_HAZARD_EN.md)  ·  [中文](FINDINGS_客流分析.md)  ·  [Full report](report-en.docx)

## Dense areas record more check-ins

Among 51,318 venues with check-ins, the densest group recorded 4.92 times the median monthly check-ins of the sparsest. The shares marked closed were 44.81% and 23.69%, respectively.

![Dense areas record more check-ins](charts/fig23_density_tension.png)

| Group | Within 1 km | Listings | Median / mo. | Closed |
| --- | ---: | ---: | ---: | ---: |
| D1 | 0–8 | 5,779 | 0.49 | 23.69% |
| D5 | 27–33 | 4,840 | 0.97 | 31.01% |
| D10 | 243–1,336 | 5,117 | 2.43 | 44.81% |

We divided each store’s check-ins (8,515,582 total) by the span from first to last check-in, with a one-month minimum. Neighbors include all other sampled venues within 1 km. Ties stay together. Stores may have operated at different times.

> Across all listings, D10 starts at 245 neighbors. D1 and D10 have 23.72% and 46.29% closed. The top density quartile had a higher closed share than the bottom in 16 of 16 cities with at least 400 listings. Only 9 rose at every step.

## Ratings and check-in intensity

With category, price and other listing attributes held constant, a one-standard-deviation increase in rating was associated with 19.77% higher monthly check-in intensity. The standardized delivery estimate was -1.71%.

![Ratings and check-in intensity](charts/fig22_traffic_drivers.png)

| Predictor | Per SD | 95% low | 95% high | No flags |
| --- | ---: | ---: | ---: | ---: |
| Neighbors | +23.16% | +21.93% | +24.43% | +23.87% |
| Rating | +19.77% | +18.36% | +21.11% | +21.83% |
| Delivery | -1.71% | -2.60% | -0.82% | -0.81% |

We capped rates at the 99.5th percentile and fit log intensity on 53 predictors. In-sample R² was 0.434. Intervals use 600 store bootstrap samples. The final column drops ten missingness flags while retaining the corrected density measure.

> The small delivery estimate lies below zero. Its unit is one standard deviation of a binary field, so it cannot quantify the effect of switching delivery on. Check-ins reflect platform use and cannot directly measure footfall.

[Export checks](01_profile.md)
