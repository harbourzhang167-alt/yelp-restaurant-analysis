# Yelp restaurant study V3 — forecasting review gaps and returns

[中文](FINDINGS.md) / [English Word report](report-en.docx)

A gap means no restaurant reviews for a full calendar year. A return means at least one review in the following year. Both targets describe activity on Yelp.

## 1　Which restaurants receive reviews again?

Of 9,939 restaurants with a year of no reviews, 57.4% of those with a check-in or tip received a review the following year. With no recorded activity the rate was 19.3%. Recency helps prioritize follow-up.

![Which restaurants receive reviews again?](charts/01_recency.png)

| Last signal | Stores | Returned | 1+ review | 2+ reviews |
| --- | ---: | ---: | ---: | ---: |
| None | 7,391 | 1,430 | 19.3% | 9.1% |
| Jan–Jun | 1,174 | 536 | 45.7% | 26.2% |
| Jul–Sep | 564 | 348 | 61.7% | 36.3% |
| Oct–Dec | 810 | 579 | 71.5% | 45.8% |

We followed distinct stores with a review gap in 2018–2020 for the full following year. The difference was 38.07 percentage points. Its 95% interval was 35.93 to 40.21 points from 30,000 store-level resamples.

> Requiring at least two new reviews gives 34.7% and 9.1%. These signals describe platform activity. Confirming closure or reopening requires independent trading records.

[Supporting table](tables/when.csv)

## 2　Other activity during a review gap

Across 115,350 store-years, 13,882 had no reviews. Of these, 24.85% still had a check-in or Yelp tip. A store may appear in multiple annual cohorts.

![Other activity during a review gap](charts/02_overlap.png)

| Gap year | Eligible | No reviews | Other signal | Return |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 27,442 | 2,565 | 714 | 736 |
| 2019 | 28,886 | 2,894 | 719 | 674 |
| 2020 | 30,059 | 4,480 | 1,115 | 1,483 |
| 2021 | 28,963 | 3,943 | 901 | Unknown |

Each of the two preceding years needed at least one review, with five or more reviews to date. Daily counts matched quarterly totals by store. Data end on 19 January 2022, so returns after a 2021 gap remain unknown.

> The same direction held in all 11 cities with 30 or more stores per group. Stratifying by year and prior activity covered 89.0% of stores and gave a 31.0-point gap. Differences in platform use may still confound the result.

[Supporting table](tables/silence.csv)

## 3　Ranking stores for a review gap

Selecting the highest-scoring 10% each year gave 11,537 places. The two-year model identified 5,704 gaps, 625 more than V2 and about 149 more than sorting by time since last activity.

![Ranking stores for a review gap](charts/03_warning.png)

| Year | Places | V2 hits | V3 hits | Precision |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 2,745 | 1,046 | 1,238 | 45.1% |
| 2019 | 2,889 | 1,194 | 1,386 | 48.0% |
| 2020 | 3,006 | 1,467 | 1,618 | 53.8% |
| 2021 | 2,897 | 1,372 | 1,462 | 50.5% |

V2 uses review volume, changes, active quarters and observed age. V3 adds review timing, monthly activity, check-in and tip counts, changes and recency. All features stop at the previous year-end.

> AUC measures ranking. Training outcomes precede the test year and exclude all test stores in five folds. The two-year model ranked better than the full-history model in every gap test, supporting its use for the alert list.

[Supporting table](tables/backtests.csv)

## 4　Which gaps are more likely to end?

At the end of a full year without reviews, check-ins and tips from the gap year become available. Adding these signals improved the ranking of likely review returns in all three tests.

![Which gaps are more likely to end?](charts/04_recovery.png)

| Return year | Stores | Observed | Store AUC | City AUC |
| --- | ---: | ---: | ---: | ---: |
| 2019 | 2,565 | 28.7% | 0.8512 | 0.8519 |
| 2020 | 2,894 | 23.3% | 0.8193 | 0.8197 |
| 2021 | 4,480 | 33.1% | 0.7670 | 0.7659 |

Training includes return outcomes from 2013 through the year before each test. Separate folds hold out stores or whole cities within states and provinces. Geography defines groups. Snapshot status and 2022 activity are excluded.

> Store-held-out AUC fell to 0.767 in 2021. Predicted returns averaged 26.3%, compared with 33.1% observed. Check estimates of the total number of returns separately from ranking quality.

[Supporting table](tables/backtests.csv)

## 5　How many stores can the team review?

For a 20% shortlist, sorting by most recent activity nearly matched the model. At 30%, the model found about 91 more returns within 2,983 places across three years.

![How many stores can the team review?](charts/05_capacity.png)

| Annual share | Places | By date | Model | Gain (pp) |
| --- | ---: | ---: | ---: | ---: |
| 10% | 995 | 69.95% | 70.15% | +0.20 |
| 20% | 1,988 | 62.69% | 62.93% | +0.23 |
| 30% | 2,983 | 54.03% | 57.09% | +3.06 |
| 40% | 3,976 | 47.94% | 52.49% | +4.55 |
| 50% | 4,970 | 43.37% | 47.75% | +4.37 |

Precision is the share of listed stores receiving a review next year. We round each annual quota up and average tied selections. Intervals use 2,000 paired resamples within year, conditional on fitted scores and the chosen comparisons.

> At 20%, the 95% difference interval spans -1.03 to +1.69 points. Start with the date rule for small lists and consider the model for larger ones. Returns can occur outside either list.

[Supporting table](tables/rule_comparison.csv)

## 6　When does recalibration miss the shift?

In 2021, 13.61% of eligible stores had no reviews. The full-history estimate was 17.82%. Recalibration using the two preceding years raised it to 21.42%, an overestimate of 7.81 percentage points.

![When does recalibration miss the shift?](charts/06_calibration.png)

| Gap year | Observed | Full | Recent | Calibrated |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 9.35% | 9.96% | 10.48% | 10.42% |
| 2019 | 10.02% | 9.78% | 9.88% | 9.46% |
| 2020 | 14.90% | 9.75% | 9.89% | 9.58% |
| 2021 | 13.61% | 17.82% | 18.89% | 21.42% |

The recent model trains on just two outcome years. Recalibration fits an intercept and slope to log odds from two prior years of held-out forecasts. Each historical fit uses earlier outcomes and excludes both the outer test group and the inner scoring group.

> Bias equals the average forecast minus the observed rate. Correcting a past underestimate can overshoot in the following year. Keep this calibration as a comparison and use the unadjusted models for ranking.

[Supporting table](tables/calibration_audit.csv)

## 7　Probability errors and ranking differ

Training on the last two years improved the gap model’s Brier score each year, but its average calibration error rose. All three return models had similar overall Brier scores.

![Probability errors and ranking differ](charts/07_reliability.png)

| Model | Gap Brier | Gap ECE | Return Brier | Return ECE |
| --- | ---: | ---: | ---: | ---: |
| Full | 0.08374 | 2.91% | 0.16308 | 6.48% |
| Recent | 0.08307 | 3.25% | 0.16262 | 6.17% |
| Recalibrated | 0.08511 | 3.78% | 0.16359 | 7.31% |

Brier is the mean squared probability error. For ECE, we use ten equal-width bands per year and weight absolute forecast gaps by store count. Lower values are better. The chart pools years, so it can hide annual shifts.

> Recalibration did not lower the overall Brier score on either task. Check probability errors and list precision again in new years. Verifying closure or reopening requires independent records.

[Supporting table](tables/calibration_summary.csv)

## 8　How to read the historical forecasts

We fitted both models at 31 December 2021 using only complete outcomes available by then. The two 2022 cohorts are disjoint. Counts below describe list sizes. Full-year 2022 outcomes are unavailable.

![How to read the historical forecasts](charts/08_cutoffs.png)

| Task | Eligible | Top 10% | Top 20% | Top 30% |
| --- | ---: | ---: | ---: | ---: |
| Gap | 27,783 | 2,779 | 5,557 | 8,335 |
| Return | 3,943 | 395 | 789 | 1,183 |

The gap list uses the recent model. The return list includes full-history and last-activity ranks. The date rule favors recent activity for returns and long inactivity for gaps. Store-level scores remain local.

> Source material comes from a Yelp course export. Market coverage is uneven and check-ins begin in late 2009. Dates use the exported time basis. We compared strategies on these same backtests. Validate them on a new period before adoption.

[Supporting table](tables/forecast_summary.csv)

## Checks and limitations

We reconciled 975,546 complete-period store-quarter counts with daily reviews. Training history begins with outcome year 2008 for gaps and 2013 for returns. The ridge logistic models use training-fold imputation and scaling. Each test holds out a later year. The recent alternative uses only the two preceding complete outcome years.

Figure 5 uses paired resampling within year without adjustment for multiple comparisons. Figure 7 shows pooled probability bands with at least 30 predictions. All occupied bands are in the tables. Brier difference intervals cluster by store and hold fitted predictions fixed.

[Input audit](tables/inputs.csv) / [Activity](tables/stream.csv) / [Markets](tables/markets.csv) / [Strata](tables/adjusted.csv) / [Capacity](tables/capacity.csv) / [Reliability](tables/calibration_bins.csv)
