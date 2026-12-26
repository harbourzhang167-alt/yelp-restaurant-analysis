"""Figures 21–25, monthly check-ins per active span."""
from plate import Plate, read, np, teal, rust, info

d=read("private/07_traffic_features")
bins=[0,.1,.25,.5,1,2,5,10,25,np.inf]
p=Plate(21,"月均打卡次数分布","Distribution of monthly check-in activity",
        "Count divided by months between first and last check-in, with a one-month floor.")
p.series(["<0.1","0.1–.25",".25–.5",".5–1","1–2","2–5","5–10","10–25","25+"],
         np.histogram(d.ck_per_month,bins)[0]/len(d),"有打卡记录的门店占比     /     Share of stores")
p.finish("traffic_distribution")
co=read("07_traffic_coefs").set_index("feature")
names={"alcohol_full_bar":"Full bar","hours_days_listed":"Listed days","n_within_1_0km":"Other stores in 1 km",
       "business_stars":"Rating","is_outdoor_seating":"Outdoor seating","price_num":"Price tier",
       "is_takeout":"Takeout","is_delivery":"Delivery","has_hours":"Listed hours"}
g=co.loc[list(names)].sort_values("pct_effect_per_SD",ascending=False)
fit=info("07_traffic_fit")
p=Plate(22,"月均打卡强度与门店特征的关联","Adjusted change in check-in intensity per standard deviation",
        f"OLS on capped log intensity     •     {fit['nboot']} store bootstrap draws     •     95% intervals     •     R² {fit['r2']:.3f}")
p.bars([names[x] for x in g.index],g.pct_effect_per_SD,"{:+.1f}%",g.ci_lo_pct.to_numpy(),g.ci_hi_pct.to_numpy())
p.finish("traffic_drivers")

g=read("07_traffic_density")
p=Plate(23,"密集商圈的打卡更频繁，关闭占比也更高","More check-ins and a higher share of closed listings in dense areas",
        f"{g.n.sum():,} stores with check-ins     •     D1 to D10 ordered by the number of other sampled venues within 1 km.")
labels=[f"D{x}" for x in g.decile]
p.series(labels,g.median_traffic_per_month,"月均打卡中位数     /     Median check-ins per month","{:.2f}",teal,242,458,False)
p.series(labels,g.closure_rate,"快照关闭比例     /     Closed at snapshot","{:.1%}",rust,512,743)
p.finish("density_tension")

d=read("07_traffic_category").sort_values("median_traffic_per_month",ascending=False)
p=Plate(24,"不同品类的月均打卡中位数","Median monthly check-ins by listing category",
        "Categories may overlap. Each category shown has at least 300 eligible venues.")
p.bars([x.replace("_"," ") for x in d.category],d.median_traffic_per_month,"{:.2f}")
p.finish("category_traffic_closure")
d=read("07_by_traffic")
p=Plate(25,"按打卡强度分组的快照关闭占比","Closure shares by decile of monthly check-in activity",
        "D1 to D10 ordered by check-ins per month     •     This grouping differs from the density groups in Figure 23.")
p.series([f"D{x}" for x in d.band],d.closure,"快照关闭比例     /     Closed at snapshot")
p.finish("traffic_deciles_closure")
