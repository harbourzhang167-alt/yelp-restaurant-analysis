# Yelp restaurant study V4 — timing alerts and tracking sustained returns

[中文](FINDINGS.md) / [English Word report](report-en.docx)

A gap means no restaurant reviews for a full calendar year. A return means at least one review in the following year. Both targets describe activity on Yelp.

## 1　When should a review gap trigger an alert?

Reserving half of each annual 10% quota for March identified 1,178 more year-long review gaps than a January list alone. Each selection left 10.5 months on average to follow up.

![When should a review gap trigger an alert?](charts/01_timing.png)

| Schedule | Hits | False alerts | Precision | Hit months |
| --- | ---: | ---: | ---: | ---: |
| January | 5,704 | 5,833 | 49.4% | 68,448 |
| Jan + Mar | 6,882 | 4,655 | 59.7% | 72,582 |
| Jan + Jun | 7,780 | 3,757 | 67.4% | 67,968 |
| Quarterly | 8,814 | 2,723 | 76.4% | 64,734 |

Of 115,350 eligible store-years in 2018–2021, 13,882 had no review. Hit months sum the time left in the year for correct alerts. A false alert precedes a review. Each store can be selected once a year.

> Test January and March batches if time matters. Quarterly batches find more gaps but leave less time. A gap on Yelp cannot establish that a restaurant closed.

[Supporting table](tables/schedules.csv)

## 2　What does a June update add?

A January and June split added 2,076 hits over V3. Simply waiting until June, excluding restaurants already reviewed and reusing January ranks accounted for 1,719 of them, or 82.8%.

![What does a June update add?](charts/02_signals.png)

| June ranking | Store holdout hits | City holdout hits |
| --- | ---: | ---: |
| Keep January rank | 7,423 | 7,408 |
| Last activity date | 7,564 | 7,561 |
| Add check-ins | 7,778 | 7,775 |
| Add check-ins and tips | 7,780 | 7,782 |

January places remain spent. In June only unselected stores without reviews qualify. Two five-fold tests exclude entire stores or cities. Training uses the two prior outcome years.

> Adding current tips to check-ins gained two hits on held-out stores. Both models retain historical tips. Gains depend on the sequence and quota.

[Supporting table](tables/june_ranking.csv)

## 3　Can each quarter fill its quota?

At 20% annual capacity, 1,697 quarterly places went unused. Earlier selections and stores that received a review were no longer eligible for a later batch.

![Can each quarter fill its quota?](charts/03_capacity.png)

| Quota | Places | Selected | Hits | Unused |
| --- | ---: | ---: | ---: | ---: |
| 5% | 5,770 | 5,770 | 5,026 | 0 |
| 10% | 11,537 | 11,537 | 8,814 | 0 |
| 20% | 23,072 | 21,375 | 13,173 | 1,697 |

Annual capacity rounds up from the initial cohort. Quarterly allocations use cumulative shares. Unfilled places expire. Deferring the entire 20% quota to June leaves 2,247 places unused.

> At 10%, quarterly batches found 8,814 gaps, including 3,099 with no prior-year check-in. Report capacity, completed reviews and precision separately.

[Supporting table](tables/coverage.csv)

## 4　How much is earlier notice worth?

When the value of each hit scales with months left, equal January and March batches lead 13 one- or two-batch schedules. Adding quarterly batches does not change that result.

![How much is earlier notice worth?](charts/04_tradeoff.png)

| Power p | January | Later batch | Hits |
| --- | ---: | ---: | ---: |
| 0 | 0% | September | 10,191 |
| 0.5 | 25% | June | 8,442 |
| 1 | 50% | March | 6,882 |
| 2 | 100% | None | 5,704 |

Raise the fraction of the year remaining to power p. Table counts are unweighted. Choosing from prior years only selected the March split each year from 2019 through 2021 under linear weights.

> The three-year weighted score beat January alone by 5.3%. This scenario assumes a value for time. Intervention benefits are unknown. Set a practical deadline before use.

[Supporting table](tables/past_only.csv)

## 5　Revising the annual estimate

Averaging four years equally, the mean absolute error in the annual gap rate fell from 2.89 percentage points in January to 0.91 in June. By June some outcomes are already known.

![Revising the annual estimate](charts/05_bias.png)

| Year | Actual | January | June | Adjusted |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 9.35% | 10.48% | 10.25% | 10.10% |
| 2019 | 10.02% | 9.88% | 9.73% | 9.55% |
| 2020 | 14.90% | 9.89% | 14.22% | 14.51% |
| 2021 | 13.61% | 18.89% | 15.39% | 14.42% |

An intercept shift matches the June review-free group’s mean risk to the prior two years’ training rate. Its Brier score fell from 0.20593 to 0.20425 for 2018–2021. Lower scores indicate smaller probability errors.

> For 2015–2017, the score rose from 0.17529 to 0.17606. City holdouts showed the same reversal. Keep adjustment as a diagnostic and retain the original ranking.

[Supporting table](tables/june_calibration.csv)

## 6　How do restaurants move between states?

We followed the same 20,421 eligible restaurants from 2015 to 2021. After a gap with a check-in or tip, 53.7% of observations led to a review the next year. After complete silence, 4.4% did.

![How do restaurants move between states?](charts/06_states.png)

| Start year | Stores | Other to return | Quiet to return |
| --- | ---: | ---: | ---: |
| 2015 | 20,421 | 53.7% | 4.4% |
| 2016 | 23,372 | 57.9% | 6.4% |
| 2018 | 27,442 | 57.6% | 11.6% |

Active means reviews in both years. Return means reviews after a gap. With no reviews, Other indicates check-ins or tips and Quiet means neither. The 2015 cohort supplies 122,526 annual transitions.

> Cohorts overlap and have different follow-up lengths. Transition rates count store-years. Long quiet spells contribute several observations. No state assumes permanent closure.

[Supporting table](tables/transitions.csv)

## 7　How often does a gap recur?

Among 1,713 returns in 2016–2020 with a full next year, 672 were followed by another gap (39.2%). The same-year rate among continuously reviewed stores was 7.6%.

![How often does a gap recur?](charts/07_relapse.png)

| Year | Returns | New gaps | After return¹ | After active¹ |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 342 | 100 | 29.2% | 6.9% |
| 2017 | 348 | 124 | 35.6% | 6.1% |
| 2018 | 399 | 148 | 37.1% | 6.3% |
| 2019 | 375 | 195 | 52.0% | 10.3% |
| 2020 | 249 | 105 | 42.2% | 9.1% |

¹ Both rates measure next-year gaps. Of 2,056 distinct stores that returned, 1,007 later had another gap by 2021. Follow-up lengths vary, so those totals cannot estimate a one-year risk.

> The next-year gap rate reached 52.0% for 2019 returns. Keep following returned stores. Prior review volume and market changes may contribute to differences.

[Supporting table](tables/relapse.csv)

## 8　Predicting sustained returns at gap end

Of 10,201 gap observations, 2,710 received a review the next year. Starting one month after that first review month, we tracked four three-month blocks. Reviews appeared in at least two blocks for 1,116 cases.

![Predicting sustained returns at gap end](charts/08_persistence.png)

| Gap year | Gaps | Sustained | Share | AUC |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 2,199 | 223 | 10.1% | 0.877 |
| 2017 | 2,543 | 390 | 15.3% | 0.841 |
| 2018 | 2,565 | 282 | 11.0% | 0.821 |
| 2019 | 2,894 | 221 | 7.6% | 0.809 |

The joint target requires both events. Training gaps precede the test gap by at least two years. Sample-weighted annual AUC was 0.835 for both store and city holdouts. The V3 return ranking scored 0.840 on this target.

> With 2,041 places across annual top-fifth lists, the new model found 674 sustained returns and V3 found 673. V3 estimates any return, so its probability answers a different question.

[Supporting table](tables/persistence_capacity.csv)

## 9　Which returning stores merit follow-up?

Each month we selected the top fifth of newly returning stores. Across 48 batches and 562 places, first-month information raised sustained-return hits from 276 to 288. City holdouts rose from 278 to 291.

![Which returning stores merit follow-up?](charts/09_monthly.png)

| Gap year | Returns | Places | Old hits | New hits |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 520 | 108 | 57 | 61 |
| 2017 | 780 | 162 | 93 | 101 |
| 2018 | 736 | 152 | 68 | 65 |
| 2019 | 674 | 140 | 58 | 61 |

Both models train on returned stores. The update adds waiting time, review count in the return month, and check-ins and tips through that month. Each monthly quota rounds up independently.

> Weighted annual AUC rose from 0.598 to 0.622. Brier fell from 0.24437 to 0.23836. The 2018 gap cohort lost three hits. Use the shortlist as a guide for further review.

[Supporting table](tables/monthly_review.csv)

## 10　Where does the historical replay stop?

At 31 December 2021, 27,783 stores qualified. With a 10% quota, the January batch contains 1,389 stores and 1,390 places remain for March. Data for the second batch are incomplete.

![Where does the historical replay stop?](charts/10_plan.png)

| Budget | Total | January | March reserve |
| --- | ---: | ---: | ---: |
| 5% | 1,390 | 695 | 695 |
| 10% | 2,779 | 1,389 | 1,390 |
| 20% | 5,557 | 2,778 | 2,779 |

The export ends on 19 January 2022. The models exclude all 2022 records. The first batch uses the V3 two-year model. Store scores stay private. Full-year performance remains unknown.

> Set a minimum follow-up window and check hits, false alerts and unused places on a new period. These policies were selected retrospectively. Confirming business closure or reopening requires independent records.

[Supporting table](tables/allocation_plan.csv)

## Methods and evidence

Eligibility requires reviews in both prior years and at least five reviews to date. Check-ins and tips stop at the forecast cutoff. City folds group normalized city and state or province. Each schedule keeps the annual quota fixed. A store stays in one fold across years.

Both sustained-return models require a complete 24-month window. The second task ranks new returns within each month. Paired Brier contrasts cluster by store and condition on fitted forecasts. They omit retraining and selection uncertainty. Intercept adjustments use historical labels only.

[输入 / Inputs](tables/source_audit.csv) · [时间权重 / Time weights](tables/timing_values.csv) · [状态路径 / Paths](tables/paths.csv) · [中断时长 / Durations](tables/duration.csv)

[年度预测 / Annual tests](tables/persistence.csv) · [平均表现 / Summary](tables/persistence_summary.csv) · [误差区间 / Uncertainty](tables/persistence_delta.csv) · [训练时点 / Training windows](tables/training_windows.csv)
