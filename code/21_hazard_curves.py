"""Non-overlapping calendar-year forecast targets, with store and time holdout."""
import numpy as np
import pandas as pd
from regression import fit_apply, metric
from v2 import read, read_source, save

last_year = pd.Timestamp(read("01_inventory").max_date.dropna().max()).year-1


def review_periods():
    q = read_source("restaurant_quarterly_trajectory",
        ["business_id","review_quarter","quarterly_review_count","quarterly_avg_stars"])
    q["date"] = pd.to_datetime(q.review_quarter)
    # Full years only. Calendar quarters without reviews contribute zero volume.
    q = q[q.date.dt.year<=last_year].copy()
    q["year"] = q.date.dt.year
    q["quarter"] = q.date.dt.quarter
    q["weighted"] = q.quarterly_review_count*q.quarterly_avg_stars
    annual = q.groupby(["business_id","year"]).agg(
        count=("quarterly_review_count","sum"), active=("date","size"),
        last=("quarter","max"), weighted=("weighted","sum"))
    annual["rating"] = annual.weighted/annual["count"]
    annual["prior_total"] = annual.groupby(level=0)["count"].cumsum()
    annual = annual.reset_index()
    annual["age"] = annual.year-annual.groupby("business_id").year.transform("min")
    prior = annual[["business_id","year","count","rating"]].copy()
    prior["year"] += 1
    next_year = annual[["business_id","year","count"]].rename(columns={"count":"next"})
    next_year["year"] -= 1
    df = (annual.merge(prior,on=["business_id","year"],suffixes=("","_prev"),validate="1:1")
          .merge(next_year,on=["business_id","year"],how="left",validate="1:1"))
    df = df[df.year.between(2007,last_year-1) & df.prior_total.ge(5)].copy()
    df["log_volume"] = np.log1p(df["count"])
    df["volume_change"] = df.log_volume - np.log1p(df.count_prev)
    df["rating_change"] = df.rating-df.rating_prev
    df["silent"] = df.next.isna().astype(int)
    return df


def calendar_backtest(df):
    # The test year is the outcome year. A test store is never used for its own fit.
    ids = np.sort(df.business_id.unique())
    folds = pd.Series(np.random.default_rng(2026).permutation(len(ids)) % 5, index=ids)
    fold_id = df.business_id.map(folds).to_numpy()
    target = df.silent.to_numpy(float)
    year = df.year.to_numpy()
    base = ["log_volume","volume_change","age","active","last"]
    models = {"volume":base, "level":base+["rating"], "trend":base+["rating","rating_change"]}
    results = []
    for outcome in range(last_year-3,last_year+1):
        test = year == outcome-1
        assert not df.loc[test,"business_id"].duplicated().any()
        for label, cols in models.items():
            x = df[cols].to_numpy(float)
            predictions = np.full(len(df), np.nan)
            for fold in range(5):
                train = (fold_id != fold) & (year < outcome-1)
                held = (fold_id == fold) & test
                assert year[train].max()+1 <= outcome-1
                predictions[held] = fit_apply(x[train], target[train], x[held])
            results.append(dict(outcome_year=outcome,model=label,
                                **metric(target[test],predictions[test])))
        print("Outcomes",outcome,"tested on",int(test.sum()),"stores", flush=True)
    save("08_backtest",pd.DataFrame(results))



if __name__ == "__main__":
    calendar_backtest(review_periods())
