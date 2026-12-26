"""One data source for Markdown and editable Word editions in both languages."""
from dataclasses import dataclass
from pathlib import Path
import json
from v2 import OUT, CHARTS, read


@dataclass
class Page:
    topic: str
    title: str
    lead: str
    fig: str
    columns: list
    rows: list
    method: str
    takeaway: str


FILES = {
    "zh": ["FINDINGS.md", "FINDINGS_客流分析.md", "FINDINGS_盈利口径.md", "FINDINGS_HAZARD.md"],
    "en": ["FINDINGS_EN.md", "FINDINGS_TRAFFIC_EN.md", "FINDINGS_PROFIT_EN.md", "FINDINGS_HAZARD_EN.md"]
}
TITLES = {
    "zh": ["营业状态与外送", "打卡与商圈密度", "盈利情景与租金", "评论中断与年度回测"],
    "en": ["Operating status and delivery", "Check-ins and density", "Rent and modeled returns", "Gaps in review activity"]
}


def meta(name):
    return json.loads((OUT / (name + ".json")).read_text(encoding="utf-8"))


def pct(x):
    return f"{x:.2%}"


def num(x):
    return f"{x:,}"


def make_pages(lang):
    def t(zh, en):
        return zh if lang == "zh" else en

    s = meta("03_scope")
    d = read("03_delivery").set_index("attr_delivery")
    diff = read("03_findingB_univariate").set_index("attribute").loc["delivery"]
    g = read("03_density")
    city = read("03_cities")
    score = read("03_validation").query("fold == 'pooled'").set_index("model")
    best = score.loc["density_with_unknown"]
    tr = read("07_traffic_density")
    fit = meta("07_traffic_fit")
    co = read("07_traffic_coefs").set_index("feature")
    core = read("07_core").set_index("feature")
    pr = meta("07_profit")
    profit = read("07_profit_by_density")
    grid = read("07_sensitivity_grid")
    shares = read("07_sensitivity_shares").set_index("k")
    gap = meta("08_scope")
    odds = read("08_gap_odds").set_index("feature")
    bt = read("08_backtest").set_index(["outcome_year","model"])
    pages = []

    pages.append(Page(TITLES[lang][0],
        t("外送标记与营业状态有什么关系？","How does delivery relate to status?"),
        t(f"{s['stores']:,} 家餐厅中，快照标记关闭的有 {s['closed']:,} 家，占 {s['closed']/s['stores']:.2%}。明确提供外送的门店，关闭占比比明确不提供的低 {-100*diff['diff']:.2f} 个百分点。",
          f"The snapshot marks {s['closed']:,} of {s['stores']:,} restaurants as closed ({s['closed']/s['stores']:.2%}). The share was {-100*diff['diff']:.2f} percentage points lower for listings with delivery than for those explicitly without it."),
        "fig04_delivery_paradox.png",
        t(["外送记录","门店数","标记关闭","关闭占比"],["Delivery","Listings","Closed","Share closed"]),
        [[label, num(d.loc[k,"stores"]),num(d.loc[k,"closed"]),pct(d.loc[k,"closed_share"])]
         for k,label in [("True",t("有","Yes")), ("False",t("无","No")), ("Unknown",t("未知","Unknown"))]],
        t(f"按门店汇总，外送缺失单列。对有、无两组分别按原样本量重抽 20,000 次，两组占比之差的 95% 区间为 {100*diff.lo:.2f} 至 {100*diff.hi:.2f} 个百分点。图中各属性单独排除未知值。",
          f"We kept missing values separate. Resampling each observed group 20,000 times gives a 95% interval of {100*diff.lo:.2f} to {100*diff.hi:.2f} percentage points for yes minus no. Each attribute uses its own known responses."),
        t(f"样本含加拿大阿尔伯塔省 {s['ab']:,} 家门店，地理分布集中。外送上线时间、信息更新时间和实际停业日期均未知，不能据此断定增加外送能避免闭店。",
          f"Coverage is geographically concentrated and includes {s['ab']:,} listings in Alberta, Canada. Listing updates, delivery adoption and closure dates are unknown. The difference cannot establish that delivery prevents closure.")))

    pages.append(Page(TITLES[lang][0],
        t("换一批城市，模型还能区分营业状态吗？","Does the model transfer across cities?"),
        t(f"按城市留出后，单用星级的 AUC 为 {score.loc['stars','AUC']:.3f}。加入邻店数和资料缺失标记的模型为 {best.AUC:.3f}。该模型评分最高的一成门店中，{best.top10pct_rate:.2%} 在快照中标记关闭。",
          f"With cities held out, rating alone gave an AUC of {score.loc['stars','AUC']:.3f}. The model with local density and missingness reached {best.AUC:.3f}. Of its highest-scoring tenth, {best.top10pct_rate:.2%} were marked closed."),
        "fig06_roc.png",
        t(["模型","AUC","Brier 分数","最高一成关闭占比"],["Model","AUC","Brier score","Top tenth closed"]),
        [[label, f"{score.loc[k,'AUC']:.4f}",f"{score.loc[k,'Brier']:.4f}",pct(score.loc[k,"top10pct_rate"])]
         for k,label in [("stars",t("星级","Rating")), ("volume",t("评论量","Review count")),
                         ("original17",t("原 17 项","Original 17")),("density16",t("含密度的 16 项","Density, 16")),
                         ("density_with_unknown",t("密度与缺失标记","Density + flags"))]],
        t("按州或省及规范化城市名分成五折。同城门店始终一起留出，填补和标准化只用训练集。表中合并所有留出预测，AUC 衡量排序能力，Brier 分数越小表示概率误差越小。",
          "Each city within a state or province belonged to one of five folds. We imputed and scaled using training data only, then pooled held-out predictions. AUC measures ranking. Lower Brier scores mean smaller probability errors."),
        t("评论总量和资料完整度都可能反映门店已营业的时间。模型只能区分快照中的状态，不能用来估计新店未来一年的闭店概率。",
          "Review volume and profile completeness can reflect time in business. This model classifies current status. It cannot estimate the next-year closure risk of a new venue.")))

    a, b = tr.iloc[0], tr.iloc[-1]
    ratio = b.median_traffic_per_month/a.median_traffic_per_month
    pages.append(Page(TITLES[lang][1],
        t("密集商圈的打卡中位数更高","Dense areas record more check-ins"),
        t(f"有打卡记录的 {fit['n']:,} 家门店中，最密集组的月打卡中位数为最稀疏组的 {ratio:.2f} 倍。两组标记关闭的占比分别为 {b.closure_rate:.2%} 和 {a.closure_rate:.2%}。",
          f"Among {fit['n']:,} venues with check-ins, the densest group recorded {ratio:.2f} times the median monthly check-ins of the sparsest. The shares marked closed were {b.closure_rate:.2%} and {a.closure_rate:.2%}, respectively."),
        "fig23_density_tension.png",
        t(["门店组","1 公里内邻店","门店数","月打卡中位数","关闭占比"],["Group","Within 1 km","Listings","Median / mo.","Closed"]),
        [[f"D{int(r.decile)}",f"{int(r.low)}–{int(r.high):,}",f"{int(r.n):,}",f"{r.median_traffic_per_month:.2f}",pct(r.closure_rate)] for r in tr.iloc[[0,4,9]].itertuples()],
        t(f"将 {s['checkins']:,} 次打卡按店汇总，打卡次数除以首末打卡相隔月数，最短按一个月计。邻店包括半径内所有其他样本店，无法判断它们是否同时经营。相同邻店数归入同一组。",
          f"We divided each store’s check-ins ({s['checkins']:,} total) by the span from first to last check-in, with a one-month minimum. Neighbors include all other sampled venues within 1 km. Ties stay together. Stores may have operated at different times."),
        t(f"全样本另行分组，D10 从 {g.high.iloc[-2]+1:.0f} 家邻店起算，D1 和 D10 的关闭占比分别为 {g.closure.iloc[0]:.2%} 和 {g.closure.iloc[-1]:.2%}。在至少有 400 家样本店的 {len(city)} 座城市中，{int((city.q4>city.q1).sum())} 座的最高密度四分位关闭占比高于最低，{int(city.monotonic.sum())} 座逐档上升。",
          f"Across all listings, D10 starts at {g.low.iloc[-1]:.0f} neighbors. D1 and D10 have {g.closure.iloc[0]:.2%} and {g.closure.iloc[-1]:.2%} closed. The top density quartile had a higher closed share than the bottom in {int((city.q4>city.q1).sum())} of {len(city)} cities with at least 400 listings. Only {int(city.monotonic.sum())} rose at every step.")))

    pages.append(Page(TITLES[lang][1],
        t("评分与打卡正相关，外送关联较小","Ratings and check-in intensity"),
        t(f"控制品类、价格、营业信息等特征后，星级每高一个标准差，月打卡强度平均高 {co.loc['business_stars','pct_effect_per_SD']:.2f}%。外送记录对应的标准化差异为 {co.loc['is_delivery','pct_effect_per_SD']:.2f}%。",
          f"With category, price and other listing attributes held constant, a one-standard-deviation increase in rating was associated with {co.loc['business_stars','pct_effect_per_SD']:.2f}% higher monthly check-in intensity. The standardized delivery estimate was {co.loc['is_delivery','pct_effect_per_SD']:.2f}%."),
        "fig22_traffic_drivers.png",
        t(["变量","每标准差","95% 下限","95% 上限","无缺失标记"],["Predictor","Per SD","95% low","95% high","No flags"]),
        [[label]+[f"{co.loc[k,c]:+.2f}%" for c in ("pct_effect_per_SD","ci_lo_pct","ci_hi_pct")]+[f"{core.loc[k,'pct_per_sd']:+.2f}%"]
           for k,label in [("n_within_1_0km",t("邻店数","Neighbors")),("business_stars",t("星级","Rating")),("is_delivery",t("外送","Delivery"))]],
        t(f"对月打卡强度在第 99.5 百分位截尾后取对数，用 {fit['features']} 项变量拟合线性回归，样本内 R² 为 {fit['r2']:.3f}。按店重抽 {fit['nboot']} 次计算区间。末列移除 10 项缺失标记，保留修正后的邻店数。",
          f"We capped rates at the 99.5th percentile and fit log intensity on {fit['features']} predictors. In-sample R² was {fit['r2']:.3f}. Intervals use {fit['nboot']} store bootstrap samples. The final column drops ten missingness flags while retaining the corrected density measure."),
        t("外送的区间在零以下，但差异较小。二元变量也按一个标准差计，不能解释成开通外送后的变化。打卡受平台使用偏好影响，无法直接换算到店人数。",
          "The small delivery estimate lies below zero. Its unit is one standard deviation of a binary field, so it cannot quantify the effect of switching delivery on. Check-ins reflect platform use and cannot directly measure footfall.")))

    pages.append(Page(TITLES[lang][2],
        t("密集商圈能承受多高的租金？","How much extra rent could density cover?"),
        t(f"沿用打卡样本的密度分界，再筛出 {pr['n']:,} 家标记关闭且价格档位已知的门店。按基准假设，密集组与稀疏组的累计模拟收益相等时，月租之比为 {pr['k']:.2f} 倍。",
          f"We retained the check-in density bands and selected {pr['n']:,} closed listings with known prices. Under the base assumptions, the two extreme groups have equal cumulative modeled returns when dense-area rent is {pr['k']:.2f} times sparse-area rent."),
        "fig26_profit_breakeven.png",
        t(["分组","门店数","打卡中位数","月数中位数","情景净额 / 美元"],["Group","Listings","Check-ins¹","Months¹","Net USD²"]),
        [[f"D{r.band}", num(r.n), f"{r.V:.0f}", f"{r.M:.2f}", f"{r.net_usd:+,.0f}"] for r in profit.iloc[[0,4,9]].itertuples()],
        t(f"表中打卡数和月数分别取中位数。基准客单价 {pr['ticket']:.0f} 美元，按平均价格档调整，贡献毛利率 {pr['margin']:.0%}。假设月固定成本 {pr['fixed']:,.0f} 美元，稀疏组月租 {pr['sparse_rent']:,.0f} 美元，密集组月租为其 {pr['rent_ratio']:.0f} 倍。",
          f"¹ Separate medians of counts and spans. ² Scenario with a USD {pr['ticket']:.0f} ticket adjusted for price tier, {pr['margin']:.0%} contribution margin and USD {pr['fixed']:,.0f} monthly fixed cost. Monthly rent starts at USD {pr['sparse_rent']:,.0f} and doubles in D10."),
        t(f"每次打卡折合 {pr['c']:,.0f} 次到店是按参考收支平衡点反推的假设。观测期只覆盖首末打卡之间。表中净额属于假想门店，数据未提供真实销售额、成本或整段经营年限。",
          f"The assumed {pr['c']:,.0f} visits per check-in come from a reference break-even calculation. The span runs from first to last check-in. Each row describes a hypothetical venue. Actual sales, costs and business lifetimes are unobserved.")))

    pages.append(Page(TITLES[lang][2],
        t("换一组假设，结论会翻转吗？","How sensitive is the comparison?"),
        t(f"共计算 {len(grid):,} 种参数组合。密集组租金是稀疏组的 3 倍时，{shares.loc[3,'share']:.2%} 的组合显示密集组模拟收益较高。租金比为 4 倍时，这一占比降到 {shares.loc[4,'share']:.2%}。",
          f"We evaluated {len(grid):,} parameter combinations. With a rent ratio of 3, D10 earns more in {shares.loc[3,'share']:.2%} of cases. At 4 times the rent, its share drops to {shares.loc[4,'share']:.2%}."),
        "fig28_sensitivity_surface.png",
        t(["租金比","密集组较高的占比","差额中位数 / 美元"],["Rent ratio","D10 earns more","Median gap, USD"]),
        [[f"{k:.1f}×",pct(shares.loc[k,"share"]),f"{shares.loc[k,'median_gap']:+,.0f}"] for k in (2,3,4,6)],
        t("每个租金比下，交叉设置 11 种打卡换算系数、8 种贡献毛利率、6 种月固定成本。图中固定成本为每月 12,000 美元，表中汇总全部成本。两组观测月数不同，求临界租金时要保留固定成本差额。",
          "Each rent ratio combines 11 visit multipliers, eight margins and six monthly fixed costs. The figure holds fixed costs at USD 12,000. The table uses all costs. Unequal observation spans leave a fixed-cost difference in the rent threshold."),
        t("这些比例取决于参数范围和取点方式，不能解释为盈利概率。评估具体选址时，应先用实地到店量、真实客单价和租赁报价替换假设，并纳入仍在营业的门店。",
          "These shares depend on grid spacing and range. They cannot estimate the probability of profit. A site comparison would require measured visits, actual spending and rent quotes, plus coverage of open venues.")))

    rc = odds.loc["rating_change"]
    pages.append(Page(TITLES[lang][3],
        t("评分变化能提示评论即将中断吗？","Do rating changes signal a review gap?"),
        t(f"在 {gap['stores']:,} 家符合条件的门店、{gap['rows']:,} 个活跃门店季度中，识别出 {gap['events']:,} 次首次连续四季无评论。评分变化的优势比为 {rc.odds_ratio:.3f}，95% 区间包含 1。",
          f"Across {gap['rows']:,} active quarters from {gap['stores']:,} eligible stores, we identified {gap['events']:,} first gaps of four quarters. The odds ratio for a change in rating was {rc.odds_ratio:.3f}. Its 95% interval includes one."),
        "fig30_hazard_ratios.png",
        t(["变量","优势比","95% 下限","95% 上限"],["Predictor","Odds ratio","95% low","95% high"]),
        [[label]+[f"{odds.loc[k,c]:.3f}" for c in ("odds_ratio","lo","hi")] for k,label in [
            ("log_volume",t("近期评论量","Log count")),("volume_change",t("评论量变化","Count change")),
            ("rating",t("近期评分","Rating")),("rating_change",t("评分变化","Rating change"))]],
        t(f"累计满 5 条评论后，只在有评论的季度观察后续四季，首次中断即停止。比较最近四季和此前四季的加权评分，单列前期缺失。数据截至 {gap['cutoff']}，最后完整季度为 {gap['end']}，最后观察起点为 {gap['eligible_last']}。",
          f"After five cumulative reviews, each active quarter starts a four-quarter follow-up until the first gap. We compare review-weighted ratings across successive four-quarter windows, flagging absent history. Data end {gap['cutoff']}. The last eligible start is {gap['eligible_last']}, followed through {gap['end']}."),
        t("逻辑回归控制年份和评论历史长度，按门店聚类估计区间，表中按一个标准差计。模型不使用快照营业状态。评论可能恢复，因此事件只能解释为平台评论中断。",
          "The logistic model adjusts for year and observed age. Intervals cluster by store. Estimates are per standard deviation. We excluded snapshot status. Reviews may resume, so a gap cannot establish permanent closure.")))

    def val(year, model, col="AUC"):
        return bt.loc[(year,model),col]

    years = sorted(bt.index.get_level_values(0).unique())
    pages.append(Page(TITLES[lang][3],
        t("四轮回测均未见评分趋势改善排序","Rating trends add little in four backtests"),
        t(f"年度任务预测次年全年无评论。仅用评论活跃度，四轮留出 AUC 为 {bt.loc[(slice(None),'volume'),'AUC'].min():.3f} 至 {bt.loc[(slice(None),'volume'),'AUC'].max():.3f}。在评分水平之上加入评分变化，四轮 AUC 均略降。",
          f"The yearly test predicts a full calendar year without reviews. Activity alone gave held-out AUCs of {bt.loc[(slice(None),'volume'),'AUC'].min():.3f}–{bt.loc[(slice(None),'volume'),'AUC'].max():.3f}. Adding rating change after the rating level slightly reduced AUC in all four tests."),
        "fig31_hazard_survival_curves.png",
        t(["结果年","门店数","活跃度 AUC","平均预测","实际无评论"],["Year","Listings","Activity AUC","Predicted","Observed"]),
        [[str(y),num(val(y,"volume","n")),f"{val(y,'volume'):.4f}",pct(val(y,"volume","predicted")),pct(val(y,"volume","actual"))] for y in years],
        t("纳入此前两个自然年均有评论且累计至少 5 条的门店，允许曾经中断。每轮只用更早已观察到的结果，并按门店分五折，排除测试店的历史。活跃度包含评论量及变化、活跃季度数、末次评论季度和评论历史长度。",
          "Stores needed reviews in both prior years and at least five to date. Earlier gaps were allowed. Five store folds excluded test stores’ histories, with training outcomes confined to earlier years. Activity covers count, change, active quarters, last active quarter and observed age."),
        t(f"2020 年平均预测为 {val(2020,'volume','predicted'):.2%}，实际为 {val(2020,'volume','actual'):.2%}。排序尚可时，绝对概率仍可能明显偏低。若用于复核名单，应先用近期数据重新校准，并核实真实营业状态。",
          f"In 2020 the model predicted {val(2020,'volume','predicted'):.2%} on average and observed {val(2020,'volume','actual'):.2%}. Ranking can hold up while probabilities drift. Recalibrate on recent data and verify operating status before using a watchlist.")))
    return pages
