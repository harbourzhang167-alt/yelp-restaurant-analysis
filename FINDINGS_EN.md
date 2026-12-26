# Operating status and delivery · V2

[Check-ins and density](FINDINGS_TRAFFIC_EN.md)  ·  [Rent and modeled returns](FINDINGS_PROFIT_EN.md)  ·  [Gaps in review activity](FINDINGS_HAZARD_EN.md)  ·  [中文](FINDINGS.md)  ·  [Full report](report-en.docx)

## How does delivery relate to status?

The snapshot marks 17,282 of 52,286 restaurants as closed (33.05%). The share was 33.45 percentage points lower for listings with delivery than for those explicitly without it.

![How does delivery relate to status?](charts/fig04_delivery_paradox.png)

| Delivery | Listings | Closed | Share closed |
| --- | ---: | ---: | ---: |
| Yes | 27,567 | 5,389 | 19.55% |
| No | 17,495 | 9,273 | 53.00% |
| Unknown | 7,224 | 2,620 | 36.27% |

We kept missing values separate. Resampling each observed group 20,000 times gives a 95% interval of -34.33 to -32.57 percentage points for yes minus no. Each attribute uses its own known responses.

> Coverage is geographically concentrated and includes 2,410 listings in Alberta, Canada. Listing updates, delivery adoption and closure dates are unknown. The difference cannot establish that delivery prevents closure.

## Does the model transfer across cities?

With cities held out, rating alone gave an AUC of 0.506. The model with local density and missingness reached 0.804. Of its highest-scoring tenth, 84.99% were marked closed.

![Does the model transfer across cities?](charts/fig06_roc.png)

| Model | AUC | Brier score | Top tenth closed |
| --- | ---: | ---: | ---: |
| Rating | 0.5063 | 0.2214 | 26.22% |
| Review count | 0.6080 | 0.2142 | 46.32% |
| Original 17 | 0.7613 | 0.1778 | 76.73% |
| Density, 16 | 0.7653 | 0.1774 | 75.83% |
| Density + flags | 0.8039 | 0.1603 | 84.99% |

Each city within a state or province belonged to one of five folds. We imputed and scaled using training data only, then pooled held-out predictions. AUC measures ranking. Lower Brier scores mean smaller probability errors.

> Review volume and profile completeness can reflect time in business. This model classifies current status. It cannot estimate the next-year closure risk of a new venue.

[Within-city comparisons](charts/fig12_density_within_city.png) · [Calibration](charts/fig10_risk_deciles.png)

[Export checks](01_profile.md)
