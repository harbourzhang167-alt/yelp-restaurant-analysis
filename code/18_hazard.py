"""Risk set for the first observed four-quarter gap after eligibility.

An observation is an active calendar quarter with >=5 reviews to date.
Stop at the first active quarter followed by four complete silent quarters.
Do not use snapshot status or business attributes to define cases or predictors.
"""
import numpy as np
import pandas as pd
from v2 import read, read_source, save, summary, PRIVATE

q = read_source("restaurant_quarterly_trajectory",
    ["business_id","review_quarter","quarterly_review_count","quarterly_avg_stars"])
if q.duplicated(["business_id","review_quarter"]).any():
    raise ValueError("Duplicate store-quarter")
last = pd.Timestamp(read("01_inventory").dropna(subset=["max_date"]).max_date.max())
end = last.to_period("Q") - 1
q["date"] = pd.to_datetime(q.review_quarter)
assert q.quarterly_review_count.sum() == read("01_inventory").set_index("table").loc[
    "bdao_group4.cleaned_reviews", "read_rows"]
q = q[q.date.dt.to_period("Q")<=end].copy()
q = q.sort_values(["business_id","date"]).reset_index(drop=True)
q["t"] = q.date.dt.to_period("Q").astype(int)
q["weighted"] = q.quarterly_avg_stars*q.quarterly_review_count
g = q.groupby("business_id",sort=False)
q["store"] = g.ngroup()
q["age"] = q.t-g.t.transform("min")
q["history"] = g.quarterly_review_count.cumsum()
# Prefix sums keep calendar gaps intact without imputing zero-star ratings.
index = q.store.to_numpy(dtype=np.int64)*1000 + q.t.to_numpy()
assert q.t.max()-q.t.min()<999 and (np.diff(index)>0).all()
floor = g.t.transform("min").to_numpy()+q.store.to_numpy()*1000
def window(col, lag):
    cum = np.r_[0., q[col].cumsum().to_numpy()]
    start = np.searchsorted(index, np.maximum(floor,index-lag-3))
    stop = np.searchsorted(index, np.maximum(floor,index-lag+1))
    return cum[stop]-cum[start]

recent = window("quarterly_review_count",0)
prior = window("quarterly_review_count",4)
q["log_volume"] = np.log1p(recent)
q["volume_change"] = np.log1p(recent)-np.log1p(prior)
q["rating"] = window("weighted",0)/recent
q["rating_change"] = np.where(prior>0,q.rating-window("weighted",4)/np.maximum(prior,1),0)
q["no_prior"] = (prior==0).astype(int)
q["log_age"] = np.log1p(q.age)
q["year"] = q.date.dt.year
q["gap"] = (g.t.shift(-1).fillna(end.ordinal+1)-q.t > 4).astype(int)
eligible = q[(q.history>=5) & (q.t+4<=end.ordinal)].copy()
first = eligible.groupby("store").gap.cumsum()-eligible.gap
periods = eligible[first.eq(0)]
keep = ["store","gap","log_volume","volume_change","rating","rating_change","no_prior","log_age","year"]
assert periods.groupby("store").gap.sum().max()<=1
periods[keep].to_csv(PRIVATE/"08_gap_risk.csv.gz",index=False,compression="gzip")
summary("08_scope", rows=len(periods), stores=periods.store.nunique(), events=periods.gap.sum(),
        end=str(end), cutoff=last.date().isoformat(), source_rows=len(q), eligible_last=str(end-4))
print("Active risk periods",len(periods),"first gaps",periods.gap.sum())
