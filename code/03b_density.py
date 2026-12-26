"""Count all sample locations including closed ones. Compare with V1 when available."""
import numpy as np
import pandas as pd
from spatial import neighbors, RADII
from v2 import ROOT, features, groups, city_key, save, summary

f = features()
counts, checked, same = neighbors(f, f.category_first.fillna("Other").to_numpy())
cols = ["n_within_0_5km","n_within_1_0km","n_within_2_0km"]
f[cols] = counts
f["n_same_cat_1km"] = same
density = f.n_within_1_0km
key = city_key(f)
f["density_vs_city"] = density / density.groupby(key).transform("median").replace(0,np.nan)
assert (same <= density).all()
save("business_features", f, private=True)
g = f.groupby(groups(density)).agg(n=("is_open","size"), low=("n_within_1_0km","min"),
    high=("n_within_1_0km","max"), mean=("n_within_1_0km","mean"),
    closure=("is_open",lambda s:1-s.mean())).rename_axis("band")
save("03_density",g.reset_index())
cities = []
for city, df in f.groupby(key):
    if len(df)<400:
        continue
    rates = 1-df.groupby(groups(df.n_within_1_0km,4)).is_open.mean()
    if len(rates)!=4:
        raise ValueError(f"Cannot form four quartiles in {city}")
    label = df.city.value_counts().index[0]+", "+df.state.iloc[0]
    cities.append(dict(place=label,n=len(df),q1=rates.iloc[0],q2=rates.iloc[1],q3=rates.iloc[2],
                       q4=rates.iloc[3],gap_pp=100*(rates.iloc[3]-rates.iloc[0]),
                       monotonic=bool((np.diff(rates)>0).all())))
save("03_cities",pd.DataFrame(cities).sort_values("gap_pp",ascending=False))
baseline = ROOT/"analysis"/"out"/"business_features.csv"
comparison = []
if baseline.exists():
    old = pd.read_csv(baseline,usecols=["business_id"]+cols).set_index("business_id").reindex(f.business_id)
    if old.isna().any().any():
        raise ValueError("V1 cohort does not match current stores")
    for i, col in enumerate(cols):
        diff = counts[:,i]-old[col].to_numpy()
        comparison.append(dict(radius=RADII[i],changed=int((diff!=0).sum()),pair_gain=int(diff.sum()//2)))
summary("03_spatial_check", full_distance_checks=checked, comparison=comparison)
print(checked,"distance checks",comparison)
