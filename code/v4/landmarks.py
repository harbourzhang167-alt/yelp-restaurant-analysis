"""At each review-free landmark, compare strategies on exactly the same remaining stores."""
import os
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import numpy as np
import pandas as pd
from activity import load_activity, window, panel, FIRST, LAST, V3, report
from backtest import SPECS, PRIMARY, YEARS, START
from regression import fit_apply, metric

CUTS = (3, 6, 9)


def cohort(p,task,ids,data):
    year = p.target_year + int(task=="back")
    mask = year.between(2013 if task=="back" else 2016, LAST)
    if task=="back":
        mask &= p.silent.eq(1)
    d = p[mask].copy().reset_index(drop=True)
    d["outcome"] = year[mask].to_numpy()
    ix = ids.get_indexer(d.business_id)
    starts = (d.outcome.to_numpy()-FIRST)*12
    assert ix.min()>=0
    r = window(data["r"][0],ix,starts,12)
    y = d[task].to_numpy(int)
    np.testing.assert_array_equal(y,r.sum(axis=1)==0 if task=="silent" else r.sum(axis=1)>0)
    return d,ix,starts,r


def known_signals(d,ix,starts,data,month,task):
    # Only activity visible at this cutoff enters the extra feature block.
    cutoff = (pd.to_datetime(d.outcome.astype(str)+f"-{month+1:02d}-01")
              .to_numpy("datetime64[D]").astype("int32")-1)
    latest = d["latest_before" if task=="silent" else "latest_at_gap"].to_numpy().copy()
    columns = []
    for stream in ("c","t"):
        count,dates = data[stream]
        n = window(count,ix,starts,month)
        last = window(dates,ix,starts,month).max(axis=1)
        seen = n.sum(axis=1)>0
        assert (last<=cutoff).all() and np.array_equal(last>0,seen)
        latest = np.maximum(latest,last)
        columns.extend([seen,np.log1p(n.sum(axis=1)),(n>0).sum(axis=1),
                        np.where(seen,cutoff-last,0)])
    assert (latest<=cutoff).all()
    age = cutoff-latest
    return np.column_stack(columns).astype(float),age if task=="silent" else -age


def score(x,y,yr,fold,t,start):
    """Store- or city-held-out, using completed years before t."""
    test = yr==t
    result = np.full(test.sum(),np.nan)
    for f in range(5):
        train = (yr<t)&(yr>=start)&(fold!=f)
        assert train.any() and not np.any((yr[train]>=t)|(fold[train]==f))
        result[fold[test]==f] = fit_apply(x[train],y[train],x[test&(fold==f)])
    assert np.isfinite(result).all() and np.all((result>0)&(result<1))
    return result


def quota_weights(x,k):
    threshold = np.partition(x,-k)[-k]
    selected = x>threshold
    tie = x==threshold
    return selected.astype(float)+tie*(k-selected.sum())/tie.sum()


def interval(diff,stores):
    # Conditional paired contrast for fixed fitted forecasts, clustered by store.
    z = pd.Series(diff-diff.mean(),index=stores).groupby(level=0).sum().to_numpy()
    margin = 1.96*np.sqrt(np.dot(z,z)*len(z)/(len(z)-1))/len(diff)
    return diff.mean(),diff.mean()-margin,diff.mean()+margin


def run():
    ids,data = load_activity()
    p = panel()
    oof = pd.read_csv(V3/"private/holdouts.csv.gz",float_precision="round_trip")
    metrics,counts,groups,comparisons = [],[],[],[]
    for task in ("silent","back"):
        full,ix,starts,r = cohort(p,task,ids,data)
        features = SPECS[task][PRIMARY[task]]
        first = YEARS[task][0]
        for month in CUTS:
            risk = r[:,:month].sum(axis=1)==0
            d = full[risk].reset_index(drop=True)
            extra,date_score = known_signals(d,ix[risk],starts[risk],data,month,task)
            recent = extra[:,0].astype(bool)|extra[:,4].astype(bool)
            base = d[features].to_numpy(float)
            plus = np.column_stack([base,extra])
            yr = d.outcome.to_numpy()
            y = d[task].to_numpy(int)
            for t in YEARS[task]:
                test = yr==t
                n0 = int((full.outcome==t).sum())
                pos = int(y[test].sum())
                resolved = n0-int(test.sum())
                known = resolved if task=="back" else 0
                assert known+pos==int(full.loc[full.outcome==t,task].sum())
                counts.append(dict(task=task,month=month,year=t,original_n=n0,reviewed=resolved,
                                   unresolved=int(test.sum()),events=pos,known_events=known))
                for signal in [True,False]:
                    g = test & (recent==signal)
                    groups.append(dict(task=task,month=month,year=t,signal=signal,n=int(g.sum()),
                                       events=int(y[g].sum()),rate=y[g].mean()))
            for split in ("store_fold","city_fold"):
                fold = d[split].to_numpy(int)
                held = oof[(oof.target==task)&(oof.split==split)]
                ref = held.set_index(["business_id","outcome"])
                assert ref.index.is_unique
                errors = []
                for t in YEARS[task]:
                    test = yr==t
                    sample = d[test]
                    y0 = y[test]
                    n = len(y0)
                    observed = ref.loc[pd.MultiIndex.from_frame(sample[["business_id","outcome"]])]
                    np.testing.assert_array_equal(y0,observed.observed)
                    np.testing.assert_array_equal(fold[test],observed.fold)
                    start = t-2 if task=="silent" else START[task]
                    frozen = observed["recent2" if task=="silent" else "raw"].to_numpy()
                    old = score(base,y,yr,fold,t,start)
                    new = score(plus,y,yr,fold,t,start)
                    scores = {"jan_rank":frozen,"last_date":date_score[test],
                              "conditional":old,"updated":new}
                    orig = full[full.outcome==t]
                    n0 = len(orig)
                    known = n0-n if task=="back" else 0
                    actual = orig[task].mean()
                    jan = held[held.outcome==t]["recent2" if task=="silent" else "raw"].mean()
                    for method,prob in scores.items():
                        tag = dict(task=task,split=split,month=month,year=t,method=method)
                        is_model = method in ("conditional","updated")
                        pred = (known + prob.sum())/n0 if is_model else np.nan
                        row = dict(**tag, n=n,events=int(y0.sum()),n_start=n0,annual=actual,jan=jan,
                                   revised=pred,auc=metric(y0,prob)["AUC"],
                                   brier=np.mean((prob-y0)**2) if is_model else np.nan)
                        for pct in (10,20,30):
                            k = int(np.ceil(n*(pct/100)))
                            w = quota_weights(prob,k)
                            row[f"slots{pct}"]=k
                            row[f"hits{pct}"]=float(w@y0)
                        metrics.append(row)
                    errors.append(pd.DataFrame({"id":sample.business_id.to_numpy(),
                                  "diff":(new-y0)**2-(old-y0)**2}))
                err = pd.concat(errors)
                delta,low,high = interval(err["diff"].to_numpy(),err.id)
                comparisons.append(dict(task=task,split=split,month=month,n=len(err),
                                        stores=err.id.nunique(),delta_brier=delta,low=low,high=high))
                print(task,month,split,"N",len(err),"Brier change",round(delta,5),flush=True)
    report("landmarks",metrics)
    report("risk_sets",counts)
    report("new_signals",groups)
    report("paired_brier",comparisons)


if __name__=="__main__":
    run()
