"""Allocate exactly the V3 annual budget across two decision dates. Never refund a slot."""
import os
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import numpy as np
import pandas as pd
from activity import CACHE, load_activity, panel, report, V3
from landmarks import cohort, known_signals, score, SPECS, PRIMARY, YEARS, CUTS


def choose(prob,ok,k):
    # Stable order independent of outcomes. Ties at a cutoff are rare for continuous models.
    ids = np.flatnonzero(ok)
    assert len(ids)>=k
    ix = ids[np.argsort(-prob[ids],kind="stable")[:k]]
    selected = np.zeros(len(ok),bool)
    selected[ix]=True
    return selected


def run():
    ids,data = load_activity()
    p = panel()
    oof = pd.read_csv(V3/"private/holdouts.csv.gz",float_precision="round_trip")
    task = "silent"
    f,ix,starts,r = cohort(p,task,ids,data)
    base = f[SPECS[task][PRIMARY[task]]].to_numpy(float)
    years = f.outcome.to_numpy()
    y = f.silent.to_numpy(int)
    saved = {}
    all_rows = []
    forecasts = []
    for m in CUTS:
        unresolved = r[:,:m].sum(axis=1)==0
        features,_ = known_signals(f,ix,starts,data,m,task)
        for split in ("store_fold","city_fold"):
            fold = f[split].to_numpy(int)
            held = oof[(oof.target==task)&(oof.split==split)].set_index(["business_id","outcome"])
            for t in YEARS[task]:
                fields = dict(split=split,month=m,year=t)
                test = years==t
                label = y[test]
                remaining = unresolved[test]
                assert label[~remaining].sum()==0
                n = len(label)
                budget = int(np.ceil(n*.10))
                jan = held.loc[pd.MultiIndex.from_frame(f.loc[test,["business_id","outcome"]])]
                np.testing.assert_array_equal(jan.observed,label)
                jan_pred = jan.recent2.to_numpy()
                models = {"filter":jan_pred}
                fields_x = {"conditional":base,"updated":np.column_stack([base,features])}
                if m==6:
                    fields_x["check_only"] = np.column_stack([base,features[:,:4]])
                    fields_x["tip_only"] = np.column_stack([base,features[:,4:]])
                for tag,x in fields_x.items():
                    pred = score(x[unresolved],y[unresolved],years[unresolved],fold[unresolved],t,t-2)
                    assert len(pred)==remaining.sum()
                    fullprob = np.zeros(n)
                    fullprob[remaining]=pred
                    models[tag]=fullprob
                key=(split,t)
                if key not in saved:
                    saved[key]=pd.DataFrame({"business_id":f.loc[test,"business_id"].to_numpy(),
                        "split":split,"year":t,"observed":label,"p0":jan_pred,
                        "prior_check":f.loc[test,"c_now"].to_numpy()>0})
                saved[key]["p"+str(m)]=np.where(remaining,models["updated"],np.nan)
                # A historical proportion learned on the same eligible stores outside the test fold.
                naive = np.zeros(n)
                for g in range(5):
                    train = (years>=t-2)&(years<t)&unresolved&(fold!=g)
                    naive[remaining&(fold[test]==g)]=y[train].mean()
                pool = {"jan":jan_pred,"flat":naive}
                pool.update({k:v for k,v in models.items() if k!="filter"})
                for tag,pr in pool.items():
                    forecasts.append(dict(**fields,method=tag,n=n,unresolved=remaining.sum(),
                        rate=label.mean(),expected=pr.mean(),bias=pr.mean()-label.mean(),
                        brier_unresolved=np.mean((pr[remaining]-label[remaining])**2)
                        if tag!="jan" else np.nan))
                for share in (0,25,50,75,100):
                    early_n = budget*share//100
                    late_n = budget-early_n
                    early = choose(jan_pred,np.ones(n,bool),early_n)
                    available = remaining&~early
                    for tag,pr in models.items():
                        late = choose(pr,available,late_n)
                        keep = early|late
                        assert keep.sum()==budget and not (early&late).any()
                        all_rows.append(dict(**fields,jan_pct=share,method=tag,slots=budget,
                             jan_slots=early_n,later_slots=late_n,early_hits=int(label[early].sum()),
                             later_hits=int(label[late].sum()),total_hits=int(label[keep].sum()),
                             false_alarms=int(budget-label[keep].sum()),events=int(label.sum()),
                             slot_months=12*early_n+(12-m)*late_n,
                             hit_months=12*int(label[early].sum())+(12-m)*int(label[late].sum())))
            print("Budget checked",m,split,flush=True)
    pd.concat(list(saved.values()),ignore_index=True).to_csv(CACHE/"year_scores.csv.gz",index=False,compression="gzip")
    policy = report("budget",all_rows)
    report("totals",forecasts)
    s = policy.query("split=='store_fold' and month==6")
    summary = s.groupby(["jan_pct","method"])[["slots","total_hits"]].sum()
    assert summary.slots.eq(11537).all() and summary.loc[100].total_hits.eq(5704).all()
    print(summary.total_hits.unstack().to_string())


if __name__=="__main__":
    run()
