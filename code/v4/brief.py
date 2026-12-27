"""One set of results for the Chinese and English editions."""
from dataclasses import dataclass
from activity import read
from visuals import OUTPUTS,OUT,CHARTS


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
    def t(zh,en):
        return zh if lang=="zh" else en
    book=[]
    sched=read("schedules").query("split=='store_fold'")
    s=sched.query("budget_pct==10").groupby("schedule")[["hits","slots","errors","slot_months","hit_months"]].sum()
    labels={"january":t("年初","January"),"march":t("年初与 3 月末","Jan + Mar"),
            "june":t("年初与 6 月末","Jan + Jun"),"quarterly":t("每季","Quarterly")}
    rows=[]
    for key,label in labels.items():
        a=s.loc[key]
        rows.append([label,f"{a.hits:,}",f"{a.errors:,}",f"{a.hits/a.slots:.1%}",f"{a.hit_months:,}"])
    book.append(Page(
        t("餐厅断评预警，何时复核？","When should a review gap trigger an alert?"),
        t("2018 至 2021 年，按年复核 10% 的候选门店。把一半名额留到 3 月底，四年多命中 1,178 个全年断评的门店年度，平均还剩 10.5 个月可跟进。",
          "Reserving half of each annual 10% quota for March identified 1,178 more year-long review gaps than a January list alone. Each selection left 10.5 months on average to follow up."),
        t(["复核安排","命中","误报","命中率","命中余月"],["Schedule","Hits","False alerts","Precision","Hit months"]),rows,
        t("风险样本有 115,350 个门店年度，13,882 个全年没有评论。表中将每次命中距离年末的月数相加。误报指入选后当年仍收到评论。每年每店只占一个名额。",
          "Of 115,350 eligible store-years in 2018–2021, 13,882 had no review. Hit months sum the time left in the year for correct alerts. A false alert precedes a review. Each store can be selected once a year."),
        t("若提前跟进有价值，优先试验年初和 3 月末各半。按季分配能找到更多断评门店，但留给后续行动的时间更短。平台断评不能确认停业。",
          "Test January and March batches if time matters. Quarterly batches find more gaps but leave less time. A gap on Yelp cannot establish that a restaurant closed."),"schedules"))

    q=read("june_ranking").query("period=='2018-21'").groupby(["split","method"]).hits.sum()
    rows=[[name,f"{q['store_fold',key]:,}",f"{q['city_fold',key]:,}"] for key,name in [
          ("filter",t("保留年初排名","Keep January rank")),("last_date",t("按末次活动日","Last activity date")),
          ("check_only",t("只增补打卡","Add check-ins")),("updated",t("增补打卡及短评","Add check-ins and tips"))]]
    book.append(Page(
        t("推迟筛选和新增信号各有多少作用？","What does a June update add?"),
        t("年初与 6 月底各用约一半名额，较 V3 多命中 2,076 个门店年度。仅剔除已有评论的门店，再按年初排名补选，就能多命中 1,719 个，占增量的 82.8%。",
          "A January and June split added 2,076 hits over V3. Simply waiting until June, excluding restaurants already reviewed and reusing January ranks accounted for 1,719 of them, or 82.8%."),
        t(["年中排序","留店命中","留城命中"],["June ranking","Store holdout hits","City holdout hits"]),rows,
        t("第一批选择不退回。年中只对仍无评论、尚未入选的门店排序。两类五折回测分别排除整家门店或整个城市，训练只用前两个完整结果年。",
          "January places remain spent. In June only unselected stores without reviews qualify. Two five-fold tests exclude entire stores or cities. Training uses the two prior outcome years."),
        t("两个新增信号同时使用，比只增加打卡多命中 2 个。后者仍保留历史短评。这个差值只适用于当前名额和加入次序。",
          "Adding current tips to check-ins gained two hits on held-out stores. Both models retain historical tips. Gains depend on the sequence and quota."),"june_ranking"))

    u=sched.query("schedule=='quarterly'").groupby("budget_pct")[["slots","selected","hits","unused"]].sum()
    rows=[[f"{j}%",f"{a.slots:,}",f"{a.selected:,}",f"{a.hits:,}",f"{a.unused:,}"] for j,a in u.iterrows()]
    book.append(Page(
        t("名额越多，越需要检查剩余候选","Can each quarter fill its quota?"),
        t("按季分配时，预算为 20% 的方案有 1,697 个名额未用。前面已经复核过或已经收到评论的门店，在后面的批次中都不再符合条件。",
          "At 20% annual capacity, 1,697 quarterly places went unused. Earlier selections and stores that received a review were no longer eligible for a later batch."),
        t(["比例","名额","实选","命中","未用"],["Quota","Places","Selected","Hits","Unused"]),rows,
        t("年度名额按原候选数乘比例后向上取整，按季度累计比例分配。未使用的名额不结转。20% 预算下，若全留到 6 月底，四年共闲置 2,247 个名额。",
          "Annual capacity rounds up from the initial cohort. Quarterly allocations use cumulative shares. Unfilled places expire. Deferring the entire 20% quota to June leaves 2,247 places unused."),
        t("在 10% 预算下，季度方案命中 8,814 个，其中上年没有打卡记录的有 3,099 个。跟踪时应分别报告可选数量、实际工作量和命中率。",
          "At 10%, quarterly batches found 8,814 gaps, including 3,099 with no prior-year check-in. Report capacity, completed reviews and precision separately."),"coverage"))

    z=read("timing_values").query("split=='store_fold' and rank==1").sort_values("power")
    rows=[[f"{r.power:g}",f"{int(r.jan_pct)}%",t("无","None") if not r.update else
           t(f"{r.update} 月底",{3:"March",6:"June",9:"September"}[r.update]),f"{r.hits:,}"] for r in z.itertuples()]
    book.append(Page(
        t("提前量的价值会改变选择","How much is earlier notice worth?"),
        t("若每次命中的价值与剩余月数成正比，年初与 3 月底各半在 13 个一批或两批的方案中得分最高。加上四批方案后，结论仍然成立。",
          "When the value of each hit scales with months left, equal January and March batches lead 13 one- or two-batch schedules. Adding quarterly batches does not change that result."),
        t(["指数 p","年初使用","第二批","命中数"],["Power p","January","Later batch","Hits"]),rows,
        t("权重为剩余月数除以 12 后的 p 次幂。表中命中数未加权。让 2019 至 2021 年每一年仅根据往年成绩选择安排，线性权重下三次都选中了 3 月方案。",
          "Raise the fraction of the year remaining to power p. Table counts are unweighted. Choosing from prior years only selected the March split each year from 2019 through 2021 under linear weights."),
        t("三年按时间加权的得分高于年初一次选完 5.3%。这是情景假设，数据没有记录干预收益。实际使用前应先明确最晚可行动日期。",
          "The three-year weighted score beat January alone by 5.3%. This scenario assumes a value for time. Intervention benefits are unknown. Set a practical deadline before use."),"past_only"))

    cal=read("june_calibration").query("split=='store_fold' and period=='2018-21'")
    adj=cal.query("method=='adjusted'").set_index("year")
    rows=[[str(r.year),f"{r.observed:.2%}",f"{r.jan_rate:.2%}",f"{r.annual_est:.2%}",f"{adj.at[r.year,'annual_est']:.2%}"]
          for r in cal.query("method=='updated'").itertuples()]
    book.append(Page(
        t("年中估计全年断评率","Revising the annual estimate"),
        t("四个年份等权计算，年初断评率预测的平均绝对误差为 2.89 个百分点，6 月更新后为 0.91 个百分点。到年中时，部分门店全年是否断评已经明确。",
          "Averaging four years equally, the mean absolute error in the annual gap rate fell from 2.89 percentage points in January to 0.91 in June. By June some outcomes are already known."),
        t(["年份","实际","年初","年中","校准后"],["Year","Actual","January","June","Adjusted"]),rows,
        t("校准平移每个测试折的对数几率，使未评论组的平均预测等于前两年训练组的同期断评比例。2018 至 2021 年，未评论组的 Brier 分数从 0.20593 降至 0.20425。",
          "An intercept shift matches the June review-free group’s mean risk to the prior two years’ training rate. Its Brier score fell from 0.20593 to 0.20425 for 2018–2021. Lower scores indicate smaller probability errors."),
        t("在 2015 至 2017 年，分数反而从 0.17529 升至 0.17606。按城市留出也有同样方向的变化。保留校准对照，默认名单沿用原排序。",
          "For 2015–2017, the score rose from 0.17529 to 0.17606. City holdouts showed the same reversal. Keep adjustment as a diagnostic and retain the original ranking."),"june_calibration"))

    tr=read("transitions")
    a=tr.query("destination=='return'").pivot(index="cohort",columns="origin",values="rate")
    base=read("paths").set_index("cohort")
    rows=[[str(j),f"{int(base.at[j,'n']):,}",f"{r.other:.1%}",f"{r.quiet:.1%}"] for j,r in a.iterrows()]
    book.append(Page(
        t("同一批餐厅怎样在四种状态间转移？","How do restaurants move between states?"),
        t("固定跟踪 2015 年的 20,421 家候选门店至 2021 年。断评年有打卡或短评时，次年复评比例为 53.7%。三类活动都没有时为 4.4%。",
          "We followed the same 20,421 eligible restaurants from 2015 to 2021. After a gap with a check-in or tip, 53.7% of observations led to a review the next year. After complete silence, 4.4% did."),
        t(["起始年","门店数","其他→复评","静默→复评"],["Start year","Stores","Other to return","Quiet to return"]),rows,
        t("连续指连续两年有评论，复评指上年无评论、当年有评论。当年无评论再按有无打卡或短评分为其他和静默。2015 年队列提供 122,526 次年度转移。",
          "Active means reviews in both years. Return means reviews after a gap. With no reviews, Other indicates check-ins or tips and Quiet means neither. The 2015 cohort supplies 122,526 annual transitions."),
        t("表中三组起始年份分别建队，同一家店可以跨组。各组观察期长短不同。转移率按门店年度汇总，持续静默的门店可以贡献多行。",
          "Cohorts overlap and have different follow-up lengths. Transition rates count store-years. Long quiet spells contribute several observations. No state assumes permanent closure."),"transitions"))

    rel=read("relapse")
    rows=[]
    for j,g in rel.groupby("year"):
        r=g.set_index("origin")
        rows.append([str(j),f"{int(r.at['return','n']):,}",f"{int(r.at['return','next_gap']):,}",
                     f"{r.at['return','next_gap']/r.at['return','n']:.1%}",
                     f"{r.at['active','next_gap']/r.at['active','n']:.1%}"])
    book.append(Page(
        t("收到新评论后，下一年还会断评吗？","How often does a gap recur?"),
        t("把观察期对齐到 2016 至 2020 年，在有完整次年记录的 1,713 次复评中，672 次随后又断评，占 39.2%。同一时期连续有评组为 7.6%。",
          "Among 1,713 returns in 2016–2020 with a full next year, 672 were followed by another gap (39.2%). The same-year rate among continuously reviewed stores was 7.6%."),
        t(["当年","复评次数","再断评","复评组","连续组"],["Year","Returns","New gaps","After return¹","After active¹"]),rows,
        t("两列比例均为下一年断评率。固定队列中有 2,056 家曾复评，1,007 家在 2021 年末前再次断评。门店的后续观察期不等，不能将两数相除作为一年风险。",
          "¹ Both rates measure next-year gaps. Of 2,056 distinct stores that returned, 1,007 later had another gap by 2021. Follow-up lengths vary, so those totals cannot estimate a one-year risk."),
        t("2019 年刚复评的门店，次年断评比例达到 52.0%。复评后仍值得跟踪。历史评论基数或市场环境都可能解释组间差异。",
          "The next-year gap rate reached 52.0% for 2019 returns. Keep following returned stores. Prior review volume and market changes may contribute to differences."),"relapse"))

    perf=read("persistence").query("split=='store_fold'")
    rows=[[str(r.gap),f"{r.n:,}",f"{r.events:,}",f"{r.actual:.1%}",f"{r.auc:.3f}"]
          for r in perf.query("model=='durable'").itertuples()]
    book.append(Page(
        t("断评年末能预测持续复评吗？","Predicting sustained returns at gap end"),
        t("10,201 个断评门店年度中，2,710 个次年复评。以首条新评论所在月的次月为起点，将随后一年分成四个三个月时段，至少两个时段有评论的共 1,116 个。",
          "Of 10,201 gap observations, 2,710 received a review the next year. Starting one month after that first review month, we tracked four three-month blocks. Reviews appeared in at least two blocks for 1,116 cases."),
        t(["断评年","样本","持续复评","占比","AUC"],["Gap year","Gaps","Sustained","Share","AUC"]),rows,
        t("联合目标要求次年复评且此后持续。每轮训练只用至少早两年的断评队列。年度 AUC 按样本量加权为 0.835，按城市留出也为 0.835。V3 复评排序对同一目标为 0.840。",
          "The joint target requires both events. Training gaps precede the test gap by at least two years. Sample-weighted annual AUC was 0.835 for both store and city holdouts. The V3 return ranking scored 0.840 on this target."),
        t("各年选前 20%，共 2,041 个名额。持续复评模型命中 674 个，V3 命中 673 个。两者排序表现接近，V3 分数不能直接解释为持续复评概率。",
          "With 2,041 places across annual top-fifth lists, the new model found 674 sustained returns and V3 found 673. V3 estimates any return, so its probability answers a different question."),"persistence_capacity"))

    mon=read("monthly_review").query("split=='store_fold' and share==0.2")
    rows=[]
    for j,g in mon.groupby("gap"):
        z=g.set_index("model")
        rows.append([str(j),f"{int(z.at['first_month','n']):,}",f"{int(z.at['first_month','selected']):,}",
                     f"{z.at['gap_features','hits']:.0f}",f"{z.at['first_month','hits']:.0f}"])
    book.append(Page(
        t("已复评门店该如何按月跟踪？","Which returning stores merit follow-up?"),
        t("每个月底，从当月刚复评的门店中取前 20%。48 批共使用 562 个名额。加入首月信息后，命中持续复评的数量从 276 增至 288。按城市留出时从 278 增至 291。",
          "Each month we selected the top fifth of newly returning stores. Across 48 batches and 562 places, first-month information raised sustained-return hits from 276 to 288. City holdouts rose from 278 to 291."),
        t(["断评年","复评数","名额","原命中","新命中"],["Gap year","Returns","Places","Old hits","New hits"]),rows,
        t("两组模型都只对已复评门店拟合。新模型加入等待月数、首月评论数，以及截至该月的打卡和短评信息。每月名额独立向上取整。",
          "Both models train on returned stores. The update adds waiting time, review count in the return month, and check-ins and tips through that month. Each monthly quota rounds up independently."),
        t("年度加权 AUC 从 0.598 升至 0.622，Brier 分数从 0.24437 降至 0.23836。2018 年断评组反而少命中 3 个。建议作为跟踪线索，保留人工判断。",
          "Weighted annual AUC rose from 0.598 to 0.622. Brier fell from 0.24437 to 0.23836. The 2018 gap cohort lost three hits. Use the shortlist as a guide for further review."),"monthly_review"))

    rows=[[f"{r.budget_pct}%",f"{r.total_slots:,}",f"{r.first_batch:,}",f"{r.march_reserved:,}"]
          for r in read("allocation_plan").itertuples()]
    book.append(Page(
        t("历史名单如何使用，哪些结果仍未知？","Where does the historical replay stop?"),
        t("以 2021 年 12 月 31 日为截止日，27,783 家门店进入候选。按 10% 预算，年初选出 1,389 家，另为 3 月末保留 1,390 个名额。第二批尚无完整数据。",
          "At 31 December 2021, 27,783 stores qualified. With a 10% quota, the January batch contains 1,389 stores and 1,390 places remain for March. Data for the second batch are incomplete."),
        t(["预算","总名额","首批","3 月预留"],["Budget","Total","January","March reserve"]),rows,
        t("数据只到 2022 年 1 月 19 日，建模排除 2022 年全部记录。首批沿用 V3 近两年模型，逐店分数和名单仅保存在本地。图表中的 2022 年安排未经结果验证。",
          "The export ends on 19 January 2022. The models exclude all 2022 records. The first batch uses the V3 two-year model. Store scores stay private. Full-year performance remains unknown."),
        t("建议先固定可接受的最短跟进时间，在独立的新时期评估命中、误报和未用名额。本轮方案经过历史筛选。确认停业或复业仍需独立经营记录。",
          "Set a minimum follow-up window and check hits, false alerts and unused places on a new period. These policies were selected retrospectively. Confirming business closure or reopening requires independent records."),"allocation_plan"))
    return book
