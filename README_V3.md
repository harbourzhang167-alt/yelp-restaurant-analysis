# When do restaurant reviews stop and return?

**Yelp 餐厅研究 V3　评论中断预警与复评预测**

[中文分析](v3/FINDINGS.md) · [English analysis](v3/FINDINGS_EN.md) · [中文 Word](v3/report-zh.docx) · [English Word](v3/report-en.docx) · [Code and checks / 复现](code/v3/README.md) · [V2](README_V2.md)

When a restaurant went a full year without a Yelp review, other activity helped distinguish short gaps from longer ones. Among **9,939** restaurants with complete follow-up, **57.4%** of those with a check-in or tip during the gap received a review the following year. The rate was **19.3%** with neither signal.

对 2018 至 2020 年出现整年断评、且次年记录完整的 **9,939 家餐厅**，断评年仍有打卡或短评的一组，次年复评率为 **57.4%**。没有这两类活动的一组为 **19.3%**。平台记录能支持跟踪优先级判断，确认闭店或复业仍需独立资料。

![Share of restaurants receiving a review the following year by date of the last check-in or tip during the gap / 断评年最后一次其他活动与次年复评率](v3/charts/01_recency.png)

## Two decisions at different times · 两个预测时点

| Decision | Evidence from held-out stores | What to use |
|---|---|---|
| At year-end, which restaurants may receive no reviews next year? | At 10% capacity, the recent two-year model caught **5,704** gaps in 11,537 places across 2018–2021. V2 caught 5,079. | [Rank by recent review, check-in and tip histories](v3/tables/capacity.csv). |
| After a full year without reviews, where might reviews return? | At 20% capacity, model precision was **62.93%** versus **62.69%** by last activity. At 30%, the model caught about 91 additional returns. | [Use the date rule for a small list and consider the model at larger budgets](v3/tables/rule_comparison.csv). |

- **断评预警**　每年取风险最高的 10%，四轮回测比 V2 多命中 **625** 个门店年度。排名只使用上一年末可见的评论、打卡和短评。
- **复评预测**　完整断评年结束后才加入当年的其他活动。复核 20% 时，模型相对末次活动日期规则的精确率差为 **+0.23 个百分点**，95% 区间为 −1.03 至 +1.69。复核 30% 时，模型多找到约 **91** 家次年复评门店。
- **概率校准**　按门店和城市分别留出，使用更早年份的预测做校准。校准后两项任务的总体 Brier 分数均未下降。模型得分适合排序，估计总量需另行验证。[校准汇总](v3/tables/calibration_summary.csv)

## How reliable are the probabilities? · 预测边界

In 2021, **13.61%** of eligible restaurants received no reviews. A full-history model predicted **17.82%** on average. Recalibration on the two preceding years raised this to **21.42%**. The [annual backtests](v3/tables/backtests.csv) separate ranking accuracy from probability error. Model and budget comparisons are exploratory.

The data end on 19 January 2022. Historical scores as of 31 December 2021 remain unverified for the full year ahead. Only [list totals](v3/tables/forecast_summary.csv) are shared. The outcomes measure activity on Yelp. Independent operating records would be needed to establish closures or reopenings.

数据只到 2022 年 1 月 19 日。以 2021 年末为时点生成的两份 2022 年名单均未验证，展示版只提供汇总。不同年份的偏差可能反向，排名改善不能直接解释为概率更准。

## Earlier work and data · 历史版本与数据

[V2 overview / V2 完整入口](README_V2.md) · [营业状态](FINDINGS.md) · [打卡与密度](FINDINGS_客流分析.md) · [盈利情景](FINDINGS_盈利口径.md) · [评论中断基线](FINDINGS_HAZARD.md) · [Data access / 数据来源](DATA.md) · [License](LICENSE)

This study builds on a four-person BDAO project at the University of Auckland. The original [project overview](README_V2.md) describes the team and contributions. The showcase contains code, aggregate tables, charts and reports. Raw exports, individual scores, store lists and map caches stay local.
