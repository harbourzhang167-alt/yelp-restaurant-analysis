"""V3 rolling forecasts, calibration and fixed-budget evaluations."""
import os
for variable in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[variable]="1"
import numpy as np
import pandas as pd
from panel import PRIVATE,END,TRIALS,read,write,fit_apply,metric
from calibration import held_out,calibration_pool,recalibrate,reliability,learn_map,apply_map

BASE=["log_volume","volume_change","age","active","last"]
CALENDAR=BASE+["r_months","r_days","r_q4"]
CHECK=["c_log","c_change","c_months","c_days","c_seen"]
TIPS=["t_log","t_change","t_days","t_seen"]
PRIOR=CALENDAR+CHECK+TIPS
DURING=PRIOR+["gap_c_seen","gap_c","gap_c_h2","gap_c_q4"]
FULL=DURING+["gap_t_seen","gap_t","gap_t_h2","gap_t_q4"]
SPECS={"silent":{"v2":BASE,"reviews":CALENDAR,"reviews_check":CALENDAR+CHECK,"earlier":PRIOR},
       "back":{"reviews":CALENDAR,"earlier":PRIOR,"check_gap":DURING,"combined":FULL,
               "daily":FULL+["gap_c_days","gap_t_days"]}}
PRIMARY={"silent":"earlier","back":"daily"}
START={"silent":2008,"back":2013}
YEARS={"silent":TRIALS,"back":TRIALS[1:]}
SHARES=(.05,.10,.20,.25,.30,.40,.50)


def selection(y,scores,share):
    """Fractional assignment at a tied cutoff is the expectation under random tie breaks."""
    n=int(np.ceil(len(y)*share))
    threshold=np.partition(scores,-n)[-n]
    high=scores>threshold
    tie=scores==threshold
    hits=y[high].sum()+y[tie].mean()*(n-high.sum())
    return dict(share=share,selected=n,hits=hits,precision=hits/n,recall=hits/y.sum())


def matrix(df,target,fields):
    allowed=set(PRIOR if target=="silent" else FULL+["gap_c_days","gap_t_days"])
    if not set(fields)<=allowed:
        raise ValueError("Invalid feature or an outcome dated after the forecast origin")
    x=df[fields].to_numpy(float)
    if not np.isfinite(x).all():
        raise ValueError("Unexpected missing dates or volume")
    return x


def at_origin(panel,target):
    data=panel if target=="silent" else panel[panel.silent.eq(1)]
    data=data.copy()
    data["outcome"]=data.target_year+int(target=="back")
    future=data[data.outcome.eq(END+1)]
    hist=data[data.outcome.le(END)]
    assert future[target].isna().all() and hist[target].notna().all()
    assert future.business_id.is_unique and not hist.duplicated(["business_id","outcome"]).any()
    assert not hist[[target,"store_fold","city_fold"]].isna().any().any()
    return hist,future


def evaluate(y,p,tag,metrics,bins):
    assert np.isfinite(p).all() and np.all((p>0)&(p<1))
    m=metric(y,p)
    m["top10pct_rate"]=selection(y,p,.1)["precision"]
    m["bias"]=p.mean()-y.mean()
    m["log_loss"]=-np.mean(y*np.log(p)+(1-y)*np.log1p(-p))
    cells=reliability(y,p)
    m["ECE"]=sum(c["n"]*abs(c["predicted"]-c["actual"]) for c in cells)/len(y)
    metrics.append(dict(**tag,**m))
    bins.extend(dict(**tag,**c) for c in cells)


def forecast(target,hist,future,x,y,years,fold,rows):
    """Simulate an end-2021 scoring run. No inferred 2022 outcome is stored."""
    inputs=SPECS[target][PRIMARY[target]]
    start=START[target]
    test=matrix(future,target,inputs)
    prior=years>=start
    raw=fit_apply(x[prior],y[prior],test)
    recent=years>=END-1
    short=fit_apply(x[recent],y[recent],test)
    old=[];labels=[]
    for k in (END-1,END):
        old.append(held_out(x,y,years,fold,k,start))
        labels.append(y[years==k])
    a,b=learn_map(np.concatenate(old),np.concatenate(labels))
    df=future[["business_id"]].copy()
    df["as_of"]=str(END)+"-12-31"
    df["outcome_year"]=END+1
    df["raw"]=raw
    df["calibrated"]=apply_map(raw,a,b)
    df["recent2"]=short
    df["rank_source"]="recent2" if target=="silent" else "raw"
    df["status"]="unverified"
    df["last_activity_days"]=future.gap_wait if target=="back" else (
        np.datetime64(str(END)+"-12-31","D").astype(int)-future.latest_before)
    # The default model ranks follow the precision comparisons, not a claim
    # of universal probability improvement. Use a reproducible date tie-break.
    by="recent2" if target=="silent" else "raw"
    df=df.sort_values([by,"business_id"],ascending=[False,True]).reset_index(drop=True)
    df["rank"]=np.arange(len(df))+1
    shuffled=df.sample(frac=1,random_state=422)
    df["rank_by_date"]=shuffled.last_activity_days.rank(method="first",ascending=target=="back").astype(int)
    df["date_top20"]=df.rank_by_date<=int(np.ceil(len(df)*.20))
    df["top30"]=df["rank"]<=int(np.ceil(len(df)*.30))
    df["top10"]=df["rank"]<=int(np.ceil(len(df)*.10))
    df["top20"]=df["rank"]<=int(np.ceil(len(df)*.20))
    df.to_csv(PRIVATE/f"{target}_2022.csv.gz",index=False,compression="gzip")
    rows.append(dict(target=target,as_of=str(END)+"-12-31",year=END+1,n=len(df),
                     top10=int(df.top10.sum()),top20=int(df.top20.sum()),top30=int(df.top30.sum()),rank_source=by,
                     recent_mean=short.mean(),raw_mean=raw.mean(),
                     calibrated_mean=df.calibrated.mean(),intercept=a,slope=b,status="unverified"))


def run():
    p=pd.read_csv(PRIVATE/"panel.csv.gz",float_precision="round_trip")
    metrics=[];capacities=[];samples=[];bins=[];checks=[];forecasts=[];pred_files=[]
    for target in ("silent","back"):
        data,future=at_origin(p,target)
        years=data.outcome.to_numpy(int)
        y=data[target].to_numpy(float)
        start=START[target]
        name=PRIMARY[target]
        spec=SPECS[target]
        x=matrix(data,target,spec[name])
        forecast(target,data,future,x,y,years,data.store_fold.to_numpy(int),forecasts)
        for split in ("store_fold","city_fold"):
            fold=data[split].to_numpy(int)
            assert data.groupby("business_id" if split=="store_fold" else "location")[split].nunique().max()==1
            pool={}
            for yr in YEARS[target]:
                mask=years==yr
                test=data[mask]
                actual=y[mask]
                for t in (yr-2,yr-1):
                    if t not in pool:
                        pool[t]=calibration_pool(x,y,years,fold,t,start)
                tag=dict(target=target,split=split,outcome=yr)
                scores={}
                for model,fields in spec.items():
                    if split=="city_fold" and model not in {"v2","reviews","earlier","combined",name}:
                        continue
                    xm=x if model==name else matrix(data,target,fields)
                    scores[model]=held_out(xm,y,years,fold,yr,start)
                raw=scores[name]
                scores["recent2"]=held_out(x,y,years,fold,yr,yr-2)
                scores["calibrated"],audit=recalibrate(pool,raw,fold[mask],yr)
                checks.extend(dict(target=target,split=split,**a) for a in audit)
                for model,pred in scores.items():
                    evaluate(actual,pred,dict(**tag,model=model),metrics,bins)
                # Test diagnostics stay private. Per-year probabilities are never published.
                hold=pd.DataFrame({"business_id":test.business_id.to_numpy(),"target":target,
                    "split":split,"outcome":yr,"fold":fold[mask],"observed":actual.astype(int),
                    "raw":raw,"calibrated":scores["calibrated"],"recent2":scores["recent2"]})
                pred_files.append(hold)
                if target=="back":
                    scores["last_date"]=test.latest_at_gap.to_numpy(float)
                    scores["date_rule"]=test.other.to_numpy(float)+test.other_h2.to_numpy(float)+test.other_q4.to_numpy(float)
                    assert test.latest_at_gap.gt(test.latest_before).eq(test.other).all()
                    if split=="store_fold":
                        samples.append((yr,actual,scores))
                else:
                    scores["last_date"]=-test.latest_before.to_numpy(float)
                for model,pr in scores.items():
                    auc=metric(actual,pr)["AUC"]
                    for share in SHARES:
                        capacities.append(dict(**tag,model=model,n=len(actual),events=int(actual.sum()),
                            AUC=auc,**selection(actual,pr,share)))
                print(target,split,yr,"n",len(actual),"AUC",round(metric(actual,raw)["AUC"],4),
                      "actual/raw/cal",*[round(a.mean(),4) for a in (actual,raw,scores["calibrated"])],flush=True)
    pd.concat(pred_files).to_csv(PRIVATE/"holdouts.csv.gz",index=False,compression="gzip")
    write("backtests",pd.DataFrame(metrics))
    write("capacity",pd.DataFrame(capacities))
    write("calibration_bins",pd.DataFrame(bins))
    write("calibration_audit",pd.DataFrame(checks))
    write("forecast_summary",pd.DataFrame(forecasts))
    stability(samples)


def stability(samples):
    """Paired test-store bootstrap conditional on the fitted scores."""
    rng=np.random.default_rng(3421)
    rows=[]
    for yr,y,scores in samples:
        for ref in ("reviews","earlier","last_date","date_rule"):
            x=scores[ref];z=scores['combined']
            delta=selection(y,z,.20)['precision']-selection(y,x,.20)['precision']
            draws=[]
            for _ in range(2000):
                j=rng.integers(0,len(y),size=len(y))
                a=y[j]
                draws.append(selection(a,z[j],.2)['precision']-selection(a,x[j],.2)['precision'])
            lo,hi=np.quantile(draws,[.025,.975])
            rows.append(dict(outcome=yr,reference=ref,change=delta,low=lo,high=hi))
    write("precision_uncertainty",pd.DataFrame(rows))
    # Compare two models with a single-date rule on the same held-out stores.
    comparisons=[]
    variants=['combined','daily']
    for share in [.05,.10,.20,.25,.30,.40,.50]:
        rng=np.random.default_rng(255)
        total=0; point=np.zeros(3); resampled=np.zeros((2000,2))
        for yr,y,s in samples:
            total+=int(np.ceil(len(y)*share))
            for k,model in enumerate(variants+['last_date']):
                point[k]+=selection(y,s[model],share)['hits']
            for b in range(len(resampled)):
                idx=rng.integers(0,len(y),size=len(y))
                ys=y[idx]
                simple=selection(ys,s["last_date"][idx],share)['hits']
                for j,model in enumerate(variants):
                    resampled[b,j]+=selection(ys,s[model][idx],share)['hits']-simple
        for j,model in enumerate(variants):
            lo,hi=np.quantile(resampled[:,j]/total,[.025,.975])
            comparisons.append(dict(share=share,selected=total,model=model,model_hits=point[j],rule_hits=point[-1],
                                     diff=(point[j]-point[-1])/total,lo=lo,hi=hi))
    write('rule_comparison',pd.DataFrame(comparisons))
    print('Finished paired bootstrap comparisons.',flush=True)


if __name__=="__main__":
    run()
