# When should a review gap trigger an alert?

**Yelp 餐厅研究 V4　动态预警、复核资源分配与持续复评**

[中文报告](v4/FINDINGS.md) · [English report](v4/FINDINGS_EN.md) · [中文 Word](v4/report-zh.docx) · [English Word](v4/report-en.docx) · [Code and checks / 复现](code/v4/README.md)

A team can follow up on 10% of eligible restaurants each year. Should it choose everyone in January or keep places for later? In four historical tests, a January and March split identified **1,178 more full-year review gaps** than a January list alone. Each selection left an average of 10.5 months to act.

同样的年度名额，提前复核能争取跟进时间，稍后复核则能利用新信息。2018 至 2021 年共 115,350 个门店年度，13,882 个全年没有评论。每年选取 10%，共 11,537 个名额，每店每年最多入选一次。

![Confirmed review gaps and time left to act across schedules / 相同预算下的命中数与跟进时间](v4/charts/01_timing.png)

## Timing and capacity / 何时复核

| Review schedule | Gaps found | Precision | Mean months left |
|---|---:|---:|---:|
| January, V3 baseline | 5,704 | 49.44% | 12.0 |
| January and March | 6,882 | 59.65% | 10.5 |
| January and June | 7,780 | 67.44% | 9.0 |
| Four quarterly batches | 8,814 | 76.40% | 7.5 |

**What accounts for the gain?** Reusing January ranks after removing restaurants already reviewed by June accounts for 1,719 of the June split’s 2,076 extra hits. Adding current-year tips after check-ins adds two hits at this capacity. [Signal comparisons](v4/tables/june_ranking.csv)

**如何取舍。** 若每次命中的价值与剩余月份成正比，年初和 3 月末各半值得优先试验。只根据往年结果选方案时，2019 至 2021 年连续三年选中该安排，加权得分比年初一次选完高 5.3%。这是时间价值假设，实际干预收益仍需验证。[时间权重](v4/tables/timing_values.csv) · [名额与误报](v4/tables/schedules.csv)

## After reviews return / 复评后能否维持

We followed **20,421** restaurants from 2015 to 2021. Among 1,713 returns with a complete following year, **39.2%** led to another review gap. The comparable rate after consecutive years with reviews was **7.6%**. The same restaurant can contribute more than one observation.

![Annual transitions among continuous reviews, other activity, complete silence and returns / 四种评论活动状态的年度转移](v4/charts/06_states.png)

将首次复评后的 12 个完整月份分为四段，至少两段有评论才算持续复评。断评年末选前 20% 时，专门训练的模型命中 674 个，原 V3 排序命中 673 个。复评后再按月复核，加入首月信息，命中数由 276 升至 288。两个任务使用不同的分母和预测时点。

[Transitions / 状态转移](v4/tables/transitions.csv) · [Sustained returns / 持续复评](v4/tables/persistence_summary.csv) · [Monthly checks / 月度复核](v4/tables/monthly_review.csv)

## Evidence and earlier releases / 核验与历史版本

The data end on 19 January 2022. Tests use complete years through 2021. The [2022 replay](v4/tables/allocation_plan.csv) only reserves later places and has no verified annual outcome. These signals describe platform activity. Independent operating records would be needed to establish closure or reopening.

展示版只含分析代码、汇总表、图表和报告。原始数据、逐店得分、名单和中间缓存保存在本地。此项目源自奥克兰大学 BDAO 四人小组项目，项目分工见 V2 说明。

[V3 review gaps and returns](README_V3.md) · [V2 restaurant analysis](README_V2.md) · [Data access / 数据来源](DATA.md) · [Code license](LICENSE)
