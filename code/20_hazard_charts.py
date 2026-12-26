"""Quarterly review gap odds, annual tests and calendar-year calibration."""
from plate import Plate, read, info, blue, rust, teal, muted, ink

d=read("08_gap_odds")
p=Plate(30,"首次连续四季无评论的条件优势比","Odds of a first four-quarter review gap after an eligible active quarter",
        "Pooled logit     •     Odds ratio per standard deviation     •     Reference = 1     •     Store-clustered 95% intervals")
p.bars(["Recent review volume","Volume change","Rating level","Rating change","No prior reviews in window","Observed age"],
       d.odds_ratio,"{:.3f}",d.lo.to_numpy(),d.hi.to_numpy(),ref=1,color=rust)
p.finish("hazard_ratios")

d=read("08_backtest")
g=d.pivot(index="outcome_year",columns="model",values="AUC")
p=Plate(31,"加入评分变化后，次年评论中断的区分度未提高","Out-of-sample AUC for a full calendar year without reviews",
        "AUC change compares the last two models. Only earlier outcomes and other stores enter training.")
for i,(label,x) in enumerate(zip(["Year","Activity","Add rating","Add trend","AUC change"],[150,392,688,985,1275])):
    p.text(x,264,label,22,muted,True,"mm")
for i,(year,r) in enumerate(g.iterrows()):
    y=358+125*i
    p.d.rounded_rectangle((65,y-51,1415,y+51),12,"#eff5f5" if i%2==0 else "#f4f7fb")
    p.text(150,y,year,26,ink,True,"mm")
    for x,key in zip([392,688,985],["volume","level","trend"]):
        p.text(x,y,f"{r[key]:.5f}",29,blue if key=="volume" else ink,True,"mm")
    p.text(1275,y,f"{r.trend-r.level:+.5f}",26,rust,True,"mm")
p.finish("hazard_survival_curves")
d=d[d.model=="volume"]
p=Plate(32,"模型低估了 2020 年的评论中断比例","Predicted and observed annual review gaps in each test year",
        "Activity model     •     Annual roll-forward evaluation     •     A gap means no recorded review during the next year.")
p.paired(d.outcome_year,d.predicted,d.actual,["Predicted","Observed"],"{:.2%}")
p.finish("baseline_hazard")
