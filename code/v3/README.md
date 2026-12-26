# V3 replication guide · V3 复现说明

The public release includes 18 aggregate CSVs, eight figures, and the same eight sections in Chinese and English Word and Markdown reports. Two checks run without the course data. Run from the showcase repository root.

展示版可在没有原始数据时核验报告、图表和汇总表。完整训练需要课程导出表和清单。以下命令均在仓库根目录运行。

```shell
python -m pip install -r requirements.txt
python code/v3/test_v3.py
python code/v3/validate.py --published
```

## Local reproduction · 本地复跑

Use Python 3.12 and the repository requirements. Place the authorized export manifest `_manifest.json` and the following five CSVs under `data/bigquery/`. Each filename is `bdao_group4.<table>.csv`. Public Yelp JSON alone cannot reproduce the course export. For chart labels install a Chinese font recognized by the parent `chartkit.py`, such as Microsoft YaHei or Noto Sans CJK.

| Table | Fields used |
|---|---|
| cleaned_restaurants | business_id, state, city |
| restaurant_quarterly_trajectory | business_id, review_quarter, quarterly_review_count |
| final_performance_master | business_id, review_date |
| cleaned_checkin_expanded | business_id, checkin_timestamp in seconds |
| yelp_tips | business_id, date |

```shell
python code/v3/run_v3.py
python code/v3/run_v3.py --validate-only
python code/v3/run_v3.py --reports-only
```

Use the first command for a full run. The next two commands independently check existing outputs or regenerate figures and reports from a completed local run. In the original data project replace `code/v3/` with `analysis/v3/`. V3 reuses `v2.py`, `regression.py` and `chartkit.py` from the parent folder. If the V2 baseline table exists, the validation step compares all four historical years. V3 writes only to `analysis/out_v3/`. Published files in `v3/` are static.

完整运行依次执行合成测试、构造样本、滚动回测、校准评估、作图、生成双语报告和验证。原始分析工程中的命令为 `python analysis/v3/run_v3.py`，可加 `--validate-only` 或 `--reports-only`。沿用同级父目录的三个共用模块。V2 无需重跑，已有基线表时自动核对。验证器针对本次导出的固定时间范围和行数设计，换用新数据时需重新核定样本口径。

## Targets and timing · 样本与时点

1. **Gap / 断评**　At the end of year t, keep restaurants reviewed in both t−1 and t with at least five reviews through t. Predict zero reviews in t+1. Repeated store-years are possible. A gap-year check-in or tip is unavailable at this origin.
2. **Return / 复评**　After confirming a full gap in t+1, use activity recorded through that year-end to predict at least one review in t+2. A second definition requires at least two reviews. The complete follow-up sample covers gaps in 2018–2020.
3. **Forecast / 名单**　Both historical lists use 31 December 2021 as the cutoff. Only the first 19 days of 2022 are observed, so neither outcome is assigned. Event dates follow the export without local time-zone conversion.

断评样本要求连续两年有评论、截至预测时累计至少 5 条。复评样本额外要求随后整年无评论。只有在该年结束后，才使用这一年的打卡和短评预测再下一年的评论。评论日期的日级汇总与 975,546 个完整期门店季度逐项相符。平台活动不能确认真实经营状态。

## Model checks · 评估方法

- **Time and groups.** For each test year, ridge logistic regression uses earlier outcome years only. Training starts in 2008 for gaps and 2013 for returns. The recent model uses just two prior outcome years. Five folds hold out whole stores. A separate run holds out normalized state and city pairs. Imputation and scaling use training data only.
- **Calibration.** For outer fold f and test year y, fit a logistic intercept and slope on out-of-fold predictions for y−2 and y−1. Each historical fit omits f and the fold being scored and uses only earlier data. The same test period is used to compare models and choose a ranking, so these are exploratory estimates.
- **Metrics.** AUC measures ranking. Lower Brier, log loss and expected calibration error (ECE) indicate smaller probability errors. ECE uses ten equal-width bands per year, with absolute errors weighted by sample size. Brier differences use paired loss and cluster by store. Uncertainty is conditional on fitted forecasts.
- **Capacity.** Round each annual quota up. A tie at the boundary gets proportional credit in backtests. For the local lists, date ties use a fixed seed and score ties use a stable store order. The simple rule prioritizes longer inactivity for gap warnings and more recent activity for returns.

训练集只使用更早的完整结果年，分别按门店、城市留出。校准使用前两年逐年留出的预测，训练校准样本时再排除当次所测分组。评估同时比较排序、概率误差与固定复核名额下的命中数。名额逐年向上取整，边界同分时按随机打破平局的期望值计数，故部分命中数带小数。对照方案由同一批回测选择，下一期仍需独立验证。

## Reading the outputs · 文件说明

| Tables under `tables/` | Contents |
|---|---|
| inputs, silence, return | Input counts, gap cohorts and follow-up |
| when, stream, prior_mode, effect_sizes | Recency, types of activity and unadjusted comparisons |
| strata, adjusted, markets | Historical activity strata, common support and city contrasts |
| backtests, capacity | Annual ranking and probability metrics, seven list sizes |
| precision_uncertainty, rule_comparison | Yearly comparisons for the combined model at 20%, and paired model-versus-date comparisons across budgets |
| calibration_audit, calibration_bins, calibration_summary | Timing and size of calibration folds, occupied bands and weighted errors |
| forecast_summary | Counts and means for the two unverified historical forecasts |

In `backtests`, `v2` is the volume baseline, `reviews` adds calendar detail, `reviews_check` adds check-ins, and `earlier` uses all three sources before the gap. For returns, `check_gap` and `combined` add gap-year check-ins and tips in turn. `daily` adds elapsed days. `raw` in the calibration tables refers to `earlier` for gaps and `daily` for returns. `recent2` refits these specifications on the last two outcome years. `calibrated` applies the historical logistic mapping to the full-history scores.

`analysis/out_v3/private/` contains the panel, held-out predictions, and the two historical score files. Keep these local. `rank` orders the warning list by `recent2` and the return list by `raw`. `rank_by_date` supports the simple rule. The top 10%, 20% and 30% flags describe review capacity.

逐店文件只保存在本地私有目录。断评名单按近两年模型排序，复评名单按全历史模型排序。小规模复评复核可直接用 `date_top20`，其他比例可按 `rank_by_date` 取前若干名。两份名单的 `status` 均为 `unverified`。
