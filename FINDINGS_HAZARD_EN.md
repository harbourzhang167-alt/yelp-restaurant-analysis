# Gaps in review activity · V2

[Operating status and delivery](FINDINGS_EN.md)  ·  [Check-ins and density](FINDINGS_TRAFFIC_EN.md)  ·  [Rent and modeled returns](FINDINGS_PROFIT_EN.md)  ·  [中文](FINDINGS_HAZARD.md)  ·  [Full report](report-en.docx)

## Do rating changes signal a review gap?

Across 714,771 active quarters from 49,763 eligible stores, we identified 28,175 first gaps of four quarters. The odds ratio for a change in rating was 1.001. Its 95% interval includes one.

![Do rating changes signal a review gap?](charts/fig30_hazard_ratios.png)

| Predictor | Odds ratio | 95% low | 95% high |
| --- | ---: | ---: | ---: |
| Log count | 0.303 | 0.296 | 0.309 |
| Count change | 1.005 | 0.979 | 1.032 |
| Rating | 0.884 | 0.874 | 0.895 |
| Rating change | 1.001 | 0.990 | 1.012 |

After five cumulative reviews, each active quarter starts a four-quarter follow-up until the first gap. We compare review-weighted ratings across successive four-quarter windows, flagging absent history. Data end 2022-01-19. The last eligible start is 2020Q4, followed through 2021Q4.

> The logistic model adjusts for year and observed age. Intervals cluster by store. Estimates are per standard deviation. We excluded snapshot status. Reviews may resume, so a gap cannot establish permanent closure.

## Rating trends add little in four backtests

The yearly test predicts a full calendar year without reviews. Activity alone gave held-out AUCs of 0.809–0.838. Adding rating change after the rating level slightly reduced AUC in all four tests.

![Rating trends add little in four backtests](charts/fig31_hazard_survival_curves.png)

| Year | Listings | Activity AUC | Predicted | Observed |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 27,442 | 0.8287 | 8.32% | 9.35% |
| 2019 | 28,886 | 0.8385 | 8.22% | 10.02% |
| 2020 | 30,059 | 0.8086 | 8.55% | 14.90% |
| 2021 | 28,963 | 0.8224 | 13.75% | 13.61% |

Stores needed reviews in both prior years and at least five to date. Earlier gaps were allowed. Five store folds excluded test stores’ histories, with training outcomes confined to earlier years. Activity covers count, change, active quarters, last active quarter and observed age.

> In 2020 the model predicted 8.55% on average and observed 14.90%. Ranking can hold up while probabilities drift. Recalibrate on recent data and verify operating status before using a watchlist.

[Predicted and observed shares](charts/fig32_baseline_hazard.png)

[Export checks](01_profile.md)
