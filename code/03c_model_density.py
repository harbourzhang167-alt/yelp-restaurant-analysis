"""Estimate snapshot discrimination in entirely held-out cities."""
import numpy as np
import pandas as pd
from v2 import ATTR, features, groups, city_key, save
from regression import fit_apply, metric

f = features().copy()
key = city_key(f)
sizes = key.value_counts().sort_index().sort_values(ascending=False,kind="stable")
loads = np.zeros(5)
assign = {}
for name,n in sizes.items():
    fold = loads.argmin()
    assign[name] = fold
    loads[fold] += n
folds = key.map(assign).to_numpy()
assert pd.notna(folds).all() and pd.Series(folds).groupby(key).nunique().max()==1
basic = ATTR+["price_num","log_reviews","std_stars","pct_neg","has_hours","hours_open_late"]
unknown = []
for c in ATTR+["price_num"]:
    unknown.append(c+"_unknown")
    f[c+"_unknown"] = f[c].isna().astype(float)
density = basic+["n_within_1_0km"]
specs = {"stars":["business_stars"], "volume":["log_reviews"],
         "original17":basic+["city_restaurant_count","city_cat_count"],
         "density16":density, "density_with_unknown":density+unknown}
y = 1-f.is_open.to_numpy(float)
rows, roc, coeffs, bands = [], [], [], []
for name,cols in specs.items():
    x = f[cols].to_numpy(float)
    scores = np.full(len(y),np.nan)
    for fold in range(5):
        held = folds==fold
        scores[held] = fit_apply(x[~held],y[~held],x[held])
        rows.append(dict(model=name,fold=str(fold+1),**metric(y[held],scores[held])))
    rows.append(dict(model=name,fold="pooled",**metric(y,scores)))
    fitted,beta = fit_apply(x,y,x,return_coef=True)
    rows.append(dict(model=name,fold="fit",**metric(y,fitted)))
    for feat,b in zip(cols,beta):
        coeffs.append(dict(model=name,feature=feat,log_odds=b,closure_OR_per_sd=np.exp(b)))
    ranked = pd.DataFrame(dict(p=scores,closed=y))
    r = ranked.groupby("p").closed.agg(["sum","size"]).sort_index(ascending=False)
    tp = np.r_[0,r["sum"].cumsum()/y.sum()]
    fp = np.r_[0,(r["size"]-r["sum"]).cumsum()/(len(y)-y.sum())]
    for i in np.unique(np.linspace(0,len(r),401).astype(int)):
        roc.append(dict(model=name,fpr=fp[i],tpr=tp[i]))
    if name in ("original17","density16","density_with_unknown"):
        g = ranked.groupby(groups(ranked.p)).agg(n=("closed","size"),pred=("p","mean"),
                                               observed=("closed","mean")).rename_axis("band")
        bands.append(g.reset_index().assign(model=name))
save("03_validation",pd.DataFrame(rows))
save("03_roc",pd.DataFrame(roc))
save("03_model_coefficients",pd.DataFrame(coeffs))
save("03_risk_deciles",pd.concat(bands))
print(pd.DataFrame(rows).query("fold=='pooled'").to_string(index=False))
