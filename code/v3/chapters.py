"""One set of numeric inputs for both Word and Markdown editions."""
from dataclasses import dataclass
from panel import read,OUT,CHARTS
from charts import OUTPUTS


@dataclass
class Page:
    title: str
    lead: str
    columns: list
    rows: list
    method: str
    decision: str
    evidence: str


def pages(lang):
    def t(c,e):
        return c if lang=="zh" else e
    book=[]
    silence=read("silence")
    returns=read("return")
    d=read("effect_sizes").set_index("target")
    a=d.loc["back"]
    b=d.loc["back2"]
    n=int(a.n1+a.n0)
    dates=read("when").set_index("when")
    trials=read("backtests").set_index(["target","split","outcome","model"])
    quota=read("capacity").query("split=='store_fold'")
    width=read("rule_comparison").query("model=='daily'").set_index("share")
    summary=read("calibration_summary").query("split=='store_fold'").set_index(["target","method"])
    forecast=read("forecast_summary").set_index("target")
    def trial(task,year,m,split="store_fold"):
        return trials.loc[(task,split,year,m)]
    def picked(task,model,share):
        return quota[(quota.target==task)&(quota.model==model)&(quota.share==share)].set_index("outcome")

    book.append(Page(
        t("一年没有评论，次年还会有人写吗？","Which restaurants receive reviews again?"),
        t(f"在 {n:,} 家全年无评论的餐厅中，仍有打卡或短评的门店次年复评率为 {a.p1:.1%}。同期三类活动都没有的门店为 {a.p0:.1%}。最近一次活动发生的时间，能帮助确定优先跟踪哪些门店。",
          f"Of {n:,} restaurants with a year of no reviews, {a.p1:.1%} of those with a check-in or tip received a review the following year. With no recorded activity the rate was {a.p0:.1%}. Recency helps prioritize follow-up."),
        t(["最后活动","门店数","复评数","至少 1 条","至少 2 条"],["Last signal","Stores","Returned","1+ review","2+ reviews"]),
        [[label,f"{dates.loc[k,'n']:,}",f"{dates.loc[k,'back']:,}",f"{dates.loc[k,'rate']:.1%}",
          f"{dates.loc[k,'back2']/dates.loc[k,'n']:.1%}"] for k,label in
         [("none",t("无","None")),("H1_only",t("上半年","Jan–Jun")),
          ("last_Q3",t("第三季度","Jul–Sep")),("last_Q4",t("第四季度","Oct–Dec"))]],
        t(f"样本为 2018 至 2020 年间出现全年无评论的不同门店，均有完整的次年观察期。两组复评率差 {a['diff']*100:.2f} 个百分点，按店重抽 30,000 次得到的 95% 区间为 {a.low*100:.2f} 至 {a.high*100:.2f} 个百分点。",
          f"We followed distinct stores with a review gap in 2018–2020 for the full following year. The difference was {a['diff']*100:.2f} percentage points. Its 95% interval was {a.low*100:.2f} to {a.high*100:.2f} points from 30,000 store-level resamples."),
        t(f"即使要求次年至少有两条评论，两个比例仍分别为 {b.p1:.1%} 和 {b.p0:.1%}。平台活动可以中断和恢复，真实营业状态还需要其他记录验证。",
          f"Requiring at least two new reviews gives {b.p1:.1%} and {b.p0:.1%}. These signals describe platform activity. Confirming closure or reopening requires independent trading records."),
        "when"))
    z=read("adjusted").set_index("strata")
    common=z.loc["prior activity"]
    markets=read("markets")
    book.append(Page(
        t("评论中断时，还有哪些活动？","Other activity during a review gap"),
        t(f"四轮回测包含 {silence.n.sum():,} 个门店年度。其中 {silence.no_reviews.sum():,} 个全年没有评论，仍有打卡或 Yelp 短评的占 {silence.other.sum()/silence.no_reviews.sum():.2%}。同一家店可以在不同年份进入风险样本。",
          f"Across {silence.n.sum():,} store-years, {silence.no_reviews.sum():,} had no reviews. Of these, {silence.other.sum()/silence.no_reviews.sum():.2%} still had a check-in or Yelp tip. A store may appear in multiple annual cohorts."),
        t(["断评年","符合条件","全年无评论","有其他活动","次年复评"],["Gap year","Eligible","No reviews","Other signal","Return"]),
        [[str(r.year),f"{r.n:,}",f"{r.no_reviews:,}",f"{r.other:,}",
          f"{int(returns[(returns.year==r.year)&(returns.signal=='all')].back.iloc[0]):,}" if r.year<2021 else t("未观察","Unknown")] for r in silence.itertuples()],
        t("要求此前两个自然年均有评论，且此前累计至少五条。清洗评论日期与季度计数逐店核对。数据截至 2022 年 1 月 19 日，故无法确认 2021 年断评门店的次年复评结果。",
          "Each of the two preceding years needed at least one review, with five or more reviews to date. Daily counts matched quarterly totals by store. Data end on 19 January 2022, so returns after a 2021 gap remain unknown."),
        t(f"在两组各至少 30 家门店的 {len(markets)} 座城市中，有其他活动组复评率都更高。按年份和历史活跃度分层，覆盖 {common.share:.1%} 的样本，差距为 {common.difference*100:.1f} 个百分点。仍可能存在用户偏好等混杂因素。",
          f"The same direction held in all {len(markets)} cities with 30 or more stores per group. Stratifying by year and prior activity covered {common.share:.1%} of stores and gave a {common.difference*100:.1f}-point gap. Differences in platform use may still confound the result."),
        "silence"))
    old=picked("silent","v2",.1)
    new=picked("silent","recent2",.1)
    rule=picked("silent","last_date",.1)
    book.append(Page(
        t("次年断评预警怎样排出优先顺序？","Ranking stores for a review gap"),
        t(f"每年选出最可能断评的前 10%，四年共 {int(new.selected.sum()):,} 个名额。最近两年训练的三来源模型命中 {new.hits.sum():,.0f} 个门店年度，比 V2 多 {new.hits.sum()-old.hits.sum():,.0f} 个，比按活动间隔排序多约 {new.hits.sum()-rule.hits.sum():,.0f} 个。",
          f"Selecting the highest-scoring 10% each year gave {new.selected.sum():,} places. The two-year model identified {new.hits.sum():,.0f} gaps, {new.hits.sum()-old.hits.sum():,.0f} more than V2 and about {new.hits.sum()-rule.hits.sum():,.0f} more than sorting by time since last activity."),
        t(["结果年","名额","V2 命中","V3 命中","V3 命中率"],["Year","Places","V2 hits","V3 hits","Precision"]),
        [[str(y),f"{r.selected:,.0f}",f"{old.loc[y,'hits']:,.0f}",f"{r.hits:,.0f}",f"{r.precision:.1%}"] for y,r in new.iterrows()],
        t("V2 使用评论量、变化、活跃季度和评论历史长度。V3 加入评论月数、距末次评论天数及打卡和短评的次数、变化与时间分布。预测时点截在上一年末，模型不会读到结果年的活动。",
          "V2 uses review volume, changes, active quarters and observed age. V3 adds review timing, monthly activity, check-in and tip counts, changes and recency. All features stop at the previous year-end."),
        t("AUC 衡量排序能力。五折中整家门店留出，训练结果年早于测试年。最近两年模型在四轮回测的 AUC 均高于全历史模型，建议用于断评名单排序。",
          "AUC measures ranking. Training outcomes precede the test year and exclude all test stores in five folds. The two-year model ranked better than the full-history model in every gap test, supporting its use for the alert list."),
        "backtests"))
    last=trial("back",2021,"daily")
    book.append(Page(
        t("评论中断之后，哪些店更可能复评？","Which gaps are more likely to end?"),
        t("把时间推进到整年无评论之后，再预测下一年是否复评。此时已能观察到断评年内的打卡和短评。加入这些信息后，三个结果年的排序能力都提高了。",
          "At the end of a full year without reviews, check-ins and tips from the gap year become available. Adding these signals improved the ranking of likely review returns in all three tests."),
        t(["复评年","门店数","实际复评","留店 AUC","留城 AUC"],["Return year","Stores","Observed","Store AUC","City AUC"]),
        [[str(y),f"{trial('back',y,'daily').n:,.0f}",f"{trial('back',y,'daily').actual:.1%}",
          f"{trial('back',y,'daily').AUC:.4f}",f"{trial('back',y,'daily','city_fold').AUC:.4f}"] for y in (2019,2020,2021)],
        t("每轮用 2013 年起至测试前一年的复评结果训练。分别按门店、按州省和规范化城市名分组留出。城市仅用于划分验证集，未用营业快照或 2022 年记录来构造预测变量。",
          "Training includes return outcomes from 2013 through the year before each test. Separate folds hold out stores or whole cities within states and provinces. Geography defines groups. Snapshot status and 2022 activity are excluded."),
        t(f"2021 年留店 AUC 降至 {last.AUC:.3f}。该年平均预测 {last.predicted:.1%}，实际复评 {last.actual:.1%}。复核名单可以按分数排序，但预计复评总数需要独立检验。",
          f"Store-held-out AUC fell to {last.AUC:.3f} in 2021. Predicted returns averaged {last.predicted:.1%}, compared with {last.actual:.1%} observed. Check estimates of the total number of returns separately from ranking quality."),
        "backtests"))
    small,big=width.loc[.2],width.loc[.3]
    book.append(Page(
        t("复核多少家，才值得用模型？","How many stores can the team review?"),
        t(f"每年只跟踪前 20% 时，按末次平台活动日期排序已接近模型表现。扩大至 30% 时，模型在三年合计 {big.selected:,.0f} 个名额中多识别约 {big.model_hits-big.rule_hits:,.0f} 家次年复评的门店。",
          f"For a 20% shortlist, sorting by most recent activity nearly matched the model. At 30%, the model found about {big.model_hits-big.rule_hits:,.0f} more returns within {big.selected:,.0f} places across three years."),
        t(["每年比例","总名额","日期规则","完整模型","命中率差"],["Annual share","Places","By date","Model","Gain (pp)"]),
        [[f"{q:.0%}",f"{r.selected:,.0f}",f"{r.rule_hits/r.selected:.2%}",
          f"{r.model_hits/r.selected:.2%}",f"{r['diff']*100:+.2f}"] for q,r in width.loc[[.1,.2,.3,.4,.5]].iterrows()],
        t("命中率为名单中次年复评的比例，差值单位为百分点。每年按相同比例取整，并列按随机入选的期望数计。按年配对重抽门店 2,000 次，区间不含模型重训和方案选择的不确定性。",
          "Precision is the share of listed stores receiving a review next year. We round each annual quota up and average tied selections. Intervals use 2,000 paired resamples within year, conditional on fitted scores and the chosen comparisons."),
        t(f"20% 名单的差值区间为 {small.lo*100:+.2f} 至 {small.hi*100:+.2f} 个百分点。日期规则适合小名单，较大名单可用模型。未入选仍可能收到评论。",
          f"At 20%, the 95% difference interval spans {small.lo*100:+.2f} to {small.hi*100:+.2f} points. Start with the date rule for small lists and consider the model for larger ones. Returns can occur outside either list."),
        "rule_comparison"))
    c=trial("silent",2021,"calibrated")
    book.append(Page(
        t("校准后，哪些年份偏差更大？","When does recalibration miss the shift?"),
        t(f"2021 年断评比例为 {c.actual:.2%}。全历史模型预测 {trial('silent',2021,'earlier').predicted:.2%}，用前两年结果重新校准后为 {c.predicted:.2%}，偏高 {c.bias*100:.2f} 个百分点。",
          f"In 2021, {c.actual:.2%} of eligible stores had no reviews. The full-history estimate was {trial('silent',2021,'earlier').predicted:.2%}. Recalibration using the two preceding years raised it to {c.predicted:.2%}, an overestimate of {c.bias*100:.2f} percentage points."),
        t(["断评年","实际","全历史","近两年","校准后"],["Gap year","Observed","Full","Recent","Calibrated"]),
        [[str(y),f"{trial('silent',y,'earlier').actual:.2%}"]+
          [f"{trial('silent',y,m).predicted:.2%}" for m in ("earlier","recent2","calibrated")] for y in range(2018,2022)],
        t("近两年模型只用前两个结果年重训。校准模型则保留全历史模型，用前两年各自的样本外分数拟合逻辑回归截距和斜率。每次同时排除外层测试组和内层校准组，历史预测只用更早的结果。",
          "The recent model trains on just two outcome years. Recalibration fits an intercept and slope to log odds from two prior years of held-out forecasts. Each historical fit uses earlier outcomes and excludes both the outer test group and the inner scoring group."),
        t("年度偏差为平均预测减去实际占比。前一年低估后，机械上调下一年预测可能进一步高估。这里保留校准对照，名单沿用未经该映射的排序。",
          "Bias equals the average forecast minus the observed rate. Correcting a past underestimate can overshoot in the following year. Keep this calibration as a comparison and use the unadjusted models for ranking."),
        "calibration_audit"))
    rows=[]
    for k,scenario in [("raw",t("全历史","Full")),("recent2",t("近两年","Recent")),("calibrated",t("历史校准","Recalibrated"))]:
        vals=[]
        for task in ["silent","back"]:
            v=summary.loc[(task,k)]
            vals.extend([f"{v.Brier:.5f}",f"{v.annual_ECE:.2%}"])
        rows.append([scenario]+vals)
    book.append(Page(
        t("概率误差与名单排序要分别评估","Probability errors and ranking differ"),
        t("断评预警使用最近两年训练后，每年的 Brier 分数都改善，但按概率分组计算的平均校准误差略有上升。复评模型的三种方案在总体 Brier 分数上相近。",
          "Training on the last two years improved the gap model’s Brier score each year, but its average calibration error rose. All three return models had similar overall Brier scores."),
        t(["模型","断评 Brier","断评 ECE","复评 Brier","复评 ECE"],["Model","Gap Brier","Gap ECE","Return Brier","Return ECE"]),rows,
        t("Brier 是预测概率与实际二元结果的均方误差。ECE 先在每个年度按 10 个百分点分箱，再按样本量加权平均预测与实际占比的绝对差。两项均越小越好。图中合并年度，分年偏差见上一页。",
          "Brier is the mean squared probability error. For ECE, we use ten equal-width bands per year and weight absolute forecast gaps by store count. Lower values are better. The chart pools years, so it can hide annual shifts."),
        t("两项任务的历史校准均未降低总体 Brier 分数。新年份应分别核验分组误差和名单命中率。模型用于确定跟踪次序，实际闭店或复业仍需独立资料。",
          "Recalibration did not lower the overall Brier score on either task. Check probability errors and list precision again in new years. Verifying closure or reopening requires independent records."),
        "calibration_summary"))
    book.append(Page(
        t("如何使用两份历史预测名单","How to read the historical forecasts"),
        t("以 2021 年 12 月 31 日为截止日，按当时已经完整观察到的结果训练并生成两份 2022 年名单。两组门店互不重叠。表中只是名单规模，无法核验 2022 全年命中数。",
          "We fitted both models at 31 December 2021 using only complete outcomes available by then. The two 2022 cohorts are disjoint. Counts below describe list sizes. Full-year 2022 outcomes are unavailable."),
        t(["任务","候选门店","前 10%","前 20%","前 30%"],["Task","Eligible","Top 10%","Top 20%","Top 30%"]),
        [[label]+[f"{forecast.loc[k,col]:,}" for col in ("n","top10","top20","top30")] for k,label in
         [("silent",t("预警","Gap")),("back",t("复评","Return"))]],
        t("断评名单按近两年模型排序。复评名单提供全历史模型和日期顺序两列。日期规则优先最近有活动的门店，断评预警的日期对照则优先最久没有活动的门店。逐店分数只保存在本地。",
          "The gap list uses the recent model. The return list includes full-history and last-activity ranks. The date rule favors recent activity for returns and long inactivity for gaps. Store-level scores remain local."),
        t("来源为 Yelp 课程导出。市场覆盖不均，打卡始于 2009 年底，年度模型的早期历史记录有局限。时间按导出值处理。所选策略经过同一批回测比较，正式采用前还需在新时期验证。",
          "Source material comes from a Yelp course export. Market coverage is uneven and check-ins begin in late 2009. Dates use the exported time basis. We compared strategies on these same backtests. Validate them on a new period before adoption."),
        "forecast_summary"))
    return book
