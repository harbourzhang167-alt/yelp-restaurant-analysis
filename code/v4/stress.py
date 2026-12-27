"""Earlier-year stress test and prevalence adjustment, using only historical labels."""
import os
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
import pandas as pd
from activity import load_activity, panel, report, window, FIRST, V3
from budget import choose
from landmarks import known_signals, score, SPECS, PRIMARY, interval
from regression import sigmoid, metric


def shift(prob, rate):
    # No test labels. Shift only the intercept so the mean matches the prior rate.
    z = np.log(prob)-np.log1p(-prob)
    assert 0 < rate < 1
    lo,hi = -40.,40.
    for _ in range(55):
        mid = (lo+hi)/2
        if sigmoid(z+mid).mean() < rate:
            lo = mid
        else:
            hi = mid
    result = sigmoid(z+mid)
    assert abs(result.mean()-rate) < 1e-10
    assert np.all(np.diff(result[np.argsort(prob)]) >= 0)
    return result


def summarize(p,y):
    bins = np.minimum(9,np.floor(10*p).astype(int))
    return dict(brier=np.mean((p-y)**2),ece=np.abs(np.bincount(bins,weights=p-y)).sum()/len(y),
                logloss=-np.mean(np.log(np.where(y==1,p,1-p))))


def run():
    ids,data=load_activity()
    d=panel().query("2013 <= target_year <= 2021").reset_index(drop=True)
    d["outcome"]=d.target_year
    yr=d.target_year.to_numpy()
    y=d.silent.to_numpy(int)
    ix=ids.get_indexer(d.business_id)
    m0=(yr-FIRST)*12
    assert ix.min()>=0
    reviews=window(data["r"][0],ix,m0,12)
    mask=reviews[:,:6].sum(axis=1)==0
    assert np.array_equal(y,reviews.sum(axis=1)==0)
    x=d[SPECS["silent"][PRIMARY["silent"]]].to_numpy(float)
    extra,days=known_signals(d,ix,m0,data,6,"silent")
    features={"conditional":x[mask],
              "tip_only":np.column_stack([x[mask],extra[mask,4:]]),
              "check_only":np.column_stack([x[mask],extra[mask,:4]]),
              "updated":np.column_stack([x[mask],extra[mask]])}
    original=pd.read_csv(V3/"private/holdouts.csv.gz",float_precision="round_trip")
    diagnostic,strategies,uncertainty=[],[],[]
    for split in ("store_fold","city_fold"):
        h=original[(original.target=="silent")&(original.split==split)].set_index(["business_id","outcome"])
        fold=d[split].to_numpy(int)
        differences=[]
        for t in range(2015,2022):
            test=yr==t
            left=mask[test]
            y0=y[test]
            z=y0[left]
            n,k=len(y0),len(z)
            assert y0.sum()==z.sum() and 0<z.sum()<k
            jan=score(x,y,yr,fold,t,t-2)
            if t>=2018:
                keys=pd.MultiIndex.from_frame(d.loc[test,["business_id","outcome"]])
                np.testing.assert_allclose(jan,h.loc[keys,"recent2"].to_numpy(),atol=1e-9)
            preds={tag:score(a,y[mask],yr[mask],fold[mask],t,t-2) for tag,a in features.items()}
            flat=np.zeros(k)
            adjusted=np.zeros(k)
            for f in range(5):
                train=(yr>=t-2)&(yr<t)&mask&(fold!=f)
                gf=(fold[test&mask]==f)
                assert not (test&train).any()
                flat[gf]=y[train].mean()
                adjusted[gf]=shift(preds["updated"][gf],y[train].mean())
            preds.update(flat=flat,adjusted=adjusted)
            group="2015-17" if t<2018 else "2018-21"
            tags=dict(period=group,split=split,year=t)
            for name,risk in preds.items():
                diagnostic.append(dict(**tags,method=name,n0=n,n=k,events=z.sum(),
                    observed=z.sum()/n,jan_rate=jan.mean(),annual_est=risk.sum()/n,
                    annual_bias=(risk.sum()-z.sum())/n,
                    auc=metric(z,risk)["AUC"] if name!="flat" else np.nan,**summarize(risk,z)))
            total=int(np.ceil(.1*n))
            first=choose(jan,np.ones(n,dtype=bool),total//2)
            remaining=left&~first
            slots=total-int(first.sum())
            picks={"jan":choose(jan,np.ones(n,dtype=bool),total)}
            ranks={"filter":jan[left],"last_date":days[test][left]}
            ranks.update({key:value for key,value in preds.items() if key!="flat"})
            for name,rank in ranks.items():
                later=choose(rank,remaining[left],slots)
                chosen=first.copy()
                chosen[left]|=later
                picks[name]=chosen
            for name,chosen in picks.items():
                assert chosen.sum()==total
                strategies.append(dict(**tags,method=name,slots=total,hits=int(y0[chosen].sum()),
                       shared_with_full=int((chosen&picks["updated"]).sum()),
                       missed_vs_full=int(y0[picks["updated"]&~chosen].sum()),
                       extra_vs_full=int(y0[chosen&~picks["updated"]].sum())))
            q=pd.DataFrame({"store":d.loc[test&mask,"business_id"].to_numpy(),"period":group})
            for method in ("conditional","check_only","adjusted","flat"):
                q[method]=(preds[method]-z)**2-(preds["updated"]-z)**2
            differences.append(q)
            print(split,t,"n",k,"full",int(y0[picks["updated"]].sum()),"check",int(y0[picks["check_only"]].sum()),flush=True)
        errors=pd.concat(differences)
        for group,b in errors.groupby("period"):
            for method in ("conditional","check_only","adjusted","flat"):
                delta,lo,hi=interval(b[method].to_numpy(),b.store)
                uncertainty.append(dict(period=group,split=split,method=method,reference="updated",
                                        n=len(b),delta=delta,low=lo,high=hi))
    report("june_calibration",diagnostic)
    report("june_ranking",strategies)
    report("june_contrasts",uncertainty)


if __name__=="__main__":
    run()
