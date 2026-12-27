# V4 reproducibility guide / 复现说明

## Public checks / 无需原始数据

From the showcase root, use Python 3.12 and the repository requirements. These checks use synthetic examples and the published aggregate evidence.

```shell
python -m pip install -r requirements.txt
python code/v4/test_v4.py
python code/v4/validate_v4.py --published
```

The full study also requires the five authorized course exports, the manifest and the V3 panel and held-out scores. See the [V3 guide](../v3/README.md) for the input schemas. In a fresh copy with authorized inputs, run V3 once before V4. V4 reads existing V3 files without replacing them.

```shell
python code/v4/run_v4.py
python code/v4/run_v4.py --validate-only
python code/v4/run_v4.py --reports-only
```

在数据工程把 `code/v4/` 改为 `analysis/v4/`。使用 `python analysis/v4/run_v4.py` 执行全流程。已生成月度缓存且输入未变时，可用 `--use-cache` 重跑模型。使用 `--reports-only` 重新生成双语图表和报告，使用 `--validate-only` 验证已有结果。图表需要父目录 `chartkit.py` 可识别的中文字体。所有新结果写入 `analysis/out_v4/`。

## Forecast origins / 预测时点

| Stage | Information available | Outcome |
|---|---|---|
| January | At least five cumulative reviews and reviews in both prior years | No review by year-end |
| End of March, June or September | Only stores still without a review, plus check-ins and tips through the cutoff | No review by year-end |
| End of gap year g | Reviews through g−1 and other activity through g | A review in g+1 followed by reviews in at least two of four three-month blocks |
| End of the return month | Only stores newly reviewed this month, including events through month-end | Same persistence criterion, conditional on return |

时间戳沿用导出值。只用 2005 至 2021 年完整记录。持续复评以首条新评论所在月的 **下一个月** 为起点，固定跟踪 12 个完整月份。首月内多条评论只能影响首月更新的特征。断评年末的联合预测以所有符合条件的断评样本为分母。首月更新的分母仅包括已复评样本。年度队列允许同一门店在不同年份重复出现。

### Training and evaluation

- V4 uses ridge logistic regression with preprocessing fitted inside each training fold. Separate five-fold runs hold out entire stores and normalized state–city pairs. Alert training uses the previous two completed outcome years. The timing study uses 2018–2021, with 2015–2017 as an earlier June comparison.
- The persistence tests cover 2016–2019 gap cohorts. Fitting starts with 2012 gaps. Both sustained-return models train only on cohorts ending by g−2 so even December returns have a full subsequent year. The V3 any-return benchmark can use gaps through g−1 because it needs only one outcome year. Treat its scores as rankings for the new target.
- AUC summarizes annual ordering and is weighted by sample size across years. Brier is mean squared probability error. Lower is better. ECE uses ten equal-width bands. Paired Brier intervals group residual differences by store and keep fitted scores fixed. They exclude uncertainty from model selection, repeated time shocks and refitting.
- 断评年末按年度选取名单。已复评门店的实际跟踪按首月分批，批次内取前 10%、20% 或 30%，每批向上取整。按整年汇总后再排名仅作对照。年度候选名单的同分处理使用固定样本顺序，按比例测算命中时对边界平分分配期望权重。

### Resource allocation / 复核资源分配

Annual slots equal the ceiling of the initial population times the chosen share. Multiple batches use differences between cumulative rounded-down shares. Earlier places stay spent. Only unselected review-free cases remain eligible. Unfilled slots expire. A quarterly schedule starts in January and updates at the ends of March, June and September.

The time scenarios use a weight of (months left / 12) raised to powers 0, 0.5, 1 or 2. Each hit contributes the stated weight. For the rolling comparison, a schedule is selected from earlier test years only. The exercise cannot identify the effect of follow-up on restaurant activity. Historical windows have been examined during exploration, so the results are retrospective.

### State transitions / 状态转移

Fix the cohort before its starting year and retain each store through 2021, including years without activity. Active means reviews in both the current and preceding years. Return means a review after a review-free year. Other means no reviews with at least one check-in or tip. Quiet means none of these signals. The four states are exhaustive. Repeated quiet years each add a transition. Structural zeros reflect definitions. No transition establishes actual trading status.

主队列从 2015 年开始，另按 2016 和 2018 年重建可重叠队列做敏感性分析。表中 `gap_years=3` 表示连续三年或更长。`flows` 的年份为转移起始年，`relapse` 只对齐 2016 至 2020 年可观察到下一年的连续有评与刚复评样本。

## Output index / 汇总表索引

| Files in `tables/` | Purpose |
|---|---|
| source_audit, risk_sets, new_signals | Input coverage and information as of each cutoff |
| landmarks, paired_brier, totals | Annual probability and ranking diagnostics |
| budget, schedules, coverage | Timing, capacity and prior check-in coverage |
| timing_values, past_only | Assumed time weights and earlier-year selection |
| june_calibration, june_ranking, june_contrasts | Seven June tests and paired loss contrasts |
| states, flows, transitions, paths, duration, relapse | Fixed-cohort annual states and observed paths |
| return_counts, delayed_returns, follow_up, return_quality | V3 cohort follow-up and sensitivity to outcome definitions |
| persistence, persistence_summary, persistence_delta | New targets, discrimination and paired probability error |
| persistence_capacity, monthly_review, training_windows | Cohort versus monthly review and leakage checks |
| allocation_plan | Initial 2022 batch sizes with no verified annual outcome |

本地 `private/` 中的 3 个压缩数组、5 个逐店压缩表不属于公开输出。`alerts.csv.gz` 中的 p0、p3、p6、p9 对应四个决策时点，缺失表示已收到评论。`batch_*` 中 −1 表示未选，0、3、6、9 表示入选时点。2022 年只有 1 月前 19 天数据，首批名单标为未验证，未生成后续名单或全年标签。
