"""Snapshot summaries. Missing attributes form a third group in every table."""
import numpy as np
import pandas as pd
from v2 import ATTR, contrast, features, groups, read_source, save, summary

f = features()
rng = np.random.default_rng(2026)
by = pd.DataFrame([contrast(f, c, rng) for c in ATTR]).sort_values("diff")
save("03_findingB_univariate", by)
delivery = f.groupby("attr_delivery").agg(
    stores=("business_id","size"), closed=("is_open",lambda s:(s==0).sum()),
    mean_stars=("business_stars","mean")).reset_index()
delivery["closed_share"] = delivery.closed/delivery.stores
save("03_delivery", delivery)
for name, col, k in [("reviewcount","business_review_count",10), ("crowding","city_cat_count",8)]:
    g = f.groupby(groups(f[col], k)).agg(n=("is_open","size"), mean=(col,"mean"),
            closure=("is_open",lambda s:1-s.mean())).rename_axis("band")
    save("03_"+name, g.reset_index())
stars = f.groupby("business_stars").agg(n=("is_open","size"),
            closure=("is_open",lambda s:1-s.mean()))
save("03_stars",stars.reset_index())
correlations = []
for col in ["business_stars","business_review_count","n_tips","total_checkins",
            "price_num","city_restaurant_count","city_cat_count"]:
    v = f[[col,"is_open"]].dropna()
    correlations.append(dict(feature=col, n=len(v), pearson=v.corr().iloc[0,1],
                             spearman=v.rank().corr().iloc[0,1]))
save("03_correlation", pd.DataFrame(correlations))
ch = read_source("checkin_restaurant_hourly",["category_major","hour","checkin_count"])
hours = ch.pivot_table(index="category_major", columns="hour", values="checkin_count",
                       aggfunc="sum", fill_value=0)
save("03_hours",hours.div(hours.sum(axis=1),axis=0).reset_index())
users = read_source("yelp_users",["review_count"]).review_count.sort_values(ascending=False)
shares = [dict(top_percent=k, share=users.iloc[:int(len(users)*k/100)].sum()/users.sum())
          for k in (1,5,10,25,50)]
save("03_user_concentration",pd.DataFrame(shares))
summary("03_scope", stores=len(f), closed=int((1-f.is_open).sum()), ab=int((f.state=="AB").sum()),
        users=len(users), n_reviews=int(f.n_reviews.sum()), checkins=int(f.total_checkins.sum()),
        tips=int(f.n_tips.sum()), distinct_coordinates=len(f.drop_duplicates(["latitude","longitude"])),
        min_reviews=f.business_review_count.min(), median_reviews=users.median(),
        price_unknown=int(f.price_num.isna().sum()))
print(delivery.to_string(index=False))
