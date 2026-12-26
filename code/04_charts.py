"""Figures 1–10. Snapshot contrasts and held-out city results."""
from plate import Plate, read, blue, rust, teal, ink, muted, rule, np

d = read("03_reviewcount")
p = Plate(1,"评论量较高的组，快照关闭比例较低","Share closed by number of reviews on the listing",
          "D1–D10     /     Fewer to more reviews     •     Lifetime volume also reflects exposure time.")
p.series(["D"+str(x) for x in d.band],d.closure,"快照关闭比例     /     Closed at snapshot")
p.finish("reviewcount_closure")

d = read("03_correlation")
p = Plate(2,"评分与营业状态的相关性较弱","Two correlation measures against open status",
          "Complete pairs for each measure     •     Positive values indicate a higher open share.")
p.paired(["Rating","Review count","Tips","Check-ins","Price tier","City size","City × category"],
         d.pearson,d.spearman,["Pearson","Spearman"],"{:+.3f}")
p.finish("corr_pearson_vs_spearman")

d = read("03_stars")
p = Plate(3,"各星级门店的关闭占比","The relationship between rating and closure is nonlinear",
          "Listing rating     /     Cross-sectional comparison     •     Percent of listings marked closed.")
p.series([f"{x:.1f} ★" for x in d.business_stars],d.closure,"快照关闭比例     /     Closed at snapshot")
p.finish("stars_nonmonotonic")

d = read("03_findingB_univariate")
u = d.loc[d.attribute=="delivery"].iloc[0]
p = Plate(4,f"有外送记录的门店，关闭比例低 {abs(u['diff'])*100:.2f} 个百分点",
          "Difference in closure shares between explicit yes and no responses",
          f"Yes minus no, percentage points     •     95% bootstrap intervals     •     {u.n_unknown:,.0f} unknown delivery records excluded.")
p.bars([s.replace("_"," ").title() for s in d.attribute],100*d["diff"],"{:+.1f} pp",
        100*d.lo.to_numpy(),100*d.hi.to_numpy(),color=rust)
p.finish("delivery_paradox")

d = read("03_model_coefficients").query("model=='density_with_unknown'")
d = d.loc[d.log_odds.abs().nlargest(10).index]
p = Plate(5,"挂牌信息的完整度也与营业状态相关","Largest standardized associations in the full snapshot model",
          "Closure odds ratio per standard deviation     •     Reference = 1     •     Adjusted associations only.")
p.bars([s.replace("is_","").replace("n_within_1_0km","neighbors in 1 km").replace("_"," ") for s in d.feature],
       d.closure_OR_per_sd,"{:.2f}×",ref=1,color=rust)
p.finish("model_forest")

d = read("03_roc")
v = read("03_validation").query("fold=='pooled'").set_index("model")
p = Plate(6,"留出整座城市，检验模型区分营业状态的能力","Snapshot classification in held-out cities",
          "Five city folds     /     Pooled out-of-fold predictions     •     The positive class is closed.")
for z in np.arange(0,1.01,.2):
    x,y=160+710*z,732-476*z
    p.d.line((x,256,x,732),rule,2)
    p.d.line((160,y,870,y),rule,2)
    p.text(x,763,f"{z:.0%}",18,muted,False,"mm")
    p.text(136,y,f"{z:.0%}",18,muted,False,"rm")
p.d.line((160,732,870,256),muted,3)
p.text(158,229,"True positive rate",19,ink,True)
p.text(518,803,"False positive rate",19,ink,True,"mm")
p.text(935,269,"Held-out AUC",25,ink,True)
for i,(m,lab,c) in enumerate([("density_with_unknown","Density + missingness",teal),
               ("density16","Density",blue),("original17","Original model",rust),
               ("volume","Review count","#8a6533"),("stars","Rating",muted)]):
    g=d[d.model==m]
    p.d.line([(160+710*x,732-476*y) for x,y in zip(g.fpr,g.tpr)],c,5)
    p.text(935,340+i*77, lab,21,c,True)
    p.text(1395,340+i*77,f"{v.loc[m,'AUC']:.4f}",24,c,True,"rm")
p.finish("roc")

d = read("03_crowding")
p = Plate(7,"同城同类门店规模与关闭占比","A city-level comparison using the first category listed",
          "Groups ordered by listing count in the same city and category     •     Categories can overlap.")
p.series([f"G{i}" for i in d.band],d.closure,"快照关闭比例     /     Closed at snapshot")
p.finish("crowding")

d=read("03_hours").set_index("category_major")
p=Plate(8,"不同品类的打卡时段","Distribution of recorded check-ins across the day",
        "Recorded hours are not adjusted to local time. Darker cells represent a larger share of each row.")
for i,(lab,row) in enumerate(d.iterrows()):
    p.text(67,299+45*i,lab,20)
    for j,v in enumerate(row):
        if i==0:
            p.text(349+j*45,248,str(j),18,muted,False,"mm")
        c=tuple(int(a+(b-a)*min(v/.14,1)) for a,b in zip((232,244,244),(0,94,97)))
        p.d.rectangle((328+j*45,279+i*45,370+j*45,319+i*45),c)
p.finish("category_hour_heatmap")

d=read("03_user_concentration")
p=Plate(9,"评论贡献集中在少数活跃用户","Cumulative share of profile review counts by user activity",
        "All user profiles in the export     •     The counts include activity beyond the restaurant subset.")
p.bars([f"Top {i}%" for i in d.top_percent],d.share)
p.finish("user_concentration")

d=read("03_risk_deciles").query("model=='density_with_unknown'")
p=Plate(10,"留出城市中各风险组的预测值与观测值","Calibration by decile of predicted snapshot closure",
        "Low to high predicted probability     •     Full model with density and missingness indicators.")
p.paired([f"D{i}" for i in d.band],d.pred,d.observed,["Predicted","Observed"])
p.finish("risk_deciles")
