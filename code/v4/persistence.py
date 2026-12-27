"""Predict two distinct outcomes at gap end and at the end of the first return month."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import numpy as np
import pandas as pd
from activity import panel,load_activity,window,report,FIRST,LAST,CACHE,V3
from backtest import SPECS,selection
from regression import fit_apply,metric

TEST=range(2016,2020)


def labels(reviews):
    """A return within 12 months and activity in two of four subsequent 3-month blocks."""
    if reviews.ndim!=2 or reviews.shape[1]!=24:
        raise ValueError("A complete 24-month outcome window is required")
    before=reviews[:,:12]>0
    returned=before.any(axis=1)
    delay=np.where(returned,before.argmax(axis=1)+1,0)
    follow=reviews[np.arange(len(reviews))[:,None],delay[:,None]+np.arange(12)]
    blocks=(follow.reshape(-1,4,3).sum(axis=2)>0).sum(axis=1)
    return returned,delay,returned&(blocks>=2),returned&(follow[:,6:].sum(axis=1)>0)


def at_return(months,delay):
    if not np.all((delay>=1)&(delay<=12)):
        raise ValueError("A first return is required")
    j=delay-1
    col=np.arange(12)[None,:]
    inputs=[delay,np.log1p(months["r"][np.arange(len(delay)),j])]
    for key in ("c","t"):
        z=months[key]
        masked=np.where(col<=j[:,None],z,0)
        inputs.extend([np.log1p(masked.sum(axis=1)),np.log1p(masked[np.arange(len(delay)),j]),
                       (masked>0).sum(axis=1)])
    return np.column_stack(inputs)


def train_index(years,fold,t,k,lag):
    idx=(years<=t-lag)&(fold!=k)
    if lag<1 or not idx.any() or years[idx].max()+lag>t:
        raise ValueError("Unfinished or empty training history")
    return idx


def forecast(x,y,years,fold,t,lag):
    test=years==t
    pred=np.full(test.sum(),np.nan)
    prior=np.full(test.sum(),np.nan)
    for k in range(5):
        train=train_index(years,fold,t,k,lag)
        sel=fold[test]==k
        pred[sel]=fit_apply(x[train],y[train].astype(float),x[test][sel])
        prior[sel]=y[train].mean()
    if not np.isfinite(pred).all() or not ((pred>0)&(pred<1)).all():
        raise ValueError("Invalid forecast")
    return pred,prior


def run():
    ids,data=load_activity()
    d=panel().query("2012<=target_year<=2019 and silent==1").reset_index(drop=True)
    gap=d.target_year.to_numpy(int)
    ix=ids.get_indexer(d.business_id)
    start=(gap+1-FIRST)*12
    assert ix.min()>=0 and (gap+2<=LAST).all()
    returns,delay,durable,late=labels(window(data["r"][0],ix,start,24))
    np.testing.assert_array_equal(d.back,returns)
    # All columns here are known at gap end. Later data enter only the second task.
    x=d[SPECS["back"]["daily"]].to_numpy(float)
    months={k:window(pair[0],ix[returns],start[returns],12) for k,pair in data.items()}
    updated=np.column_stack([x[returns],at_return(months,delay[returns])])
    v3=pd.read_csv(V3/"private/holdouts.csv.gz",float_precision="round_trip")
    results,capacity,records,history=[],[],[],[]
    for split in ("store_fold","city_fold"):
        f=d[split].to_numpy(int)
        old=v3[(v3.split==split)&(v3.target=="back")].set_index(["business_id","outcome"])
        for t in TEST:
            first,_=forecast(x,returns,gap,f,t,1)
            gt=gap==t
            if t>=2018:
                keys=pd.MultiIndex.from_arrays([d.loc[gt,"business_id"],np.full(gt.sum(),t+1)])
                np.testing.assert_allclose(first,old.loc[keys,"raw"].to_numpy(),atol=1e-9)
            for task in ("joint","after"):
                sub=np.ones(len(d),bool) if task=="joint" else returns
                use=gt&sub
                y=durable[use].astype(int)
                alt=late[use].astype(int)
                year=gap[sub]
                folds=f[sub]
                # At the end of gap year t, the latest fully observed gap cohort is t-2.
                plain,prior=forecast(x[sub],durable[sub],year,folds,t,2)
                scores={"base_rate":prior}
                if task=="joint":
                    scores.update(last_date=d.loc[use,"latest_at_gap"].to_numpy(float),
                                  v3_return=first,durable=plain)
                else:
                    fresh,_=forecast(updated,durable[sub],year,folds,t,2)
                    scores.update(gap_features=plain,first_month=fresh)
                common=dict(task=task,split=split,gap=t)
                for k in range(5):
                    train=train_index(year,folds,t,k,2)
                    history.append(dict(**common,fold=k,last_gap=year[train].max(),
                               complete_by=year[train].max()+2,train_n=train.sum(),
                               train_events=durable[sub][train].sum(),test_n=((year==t)&(folds==k)).sum()))
                rows=pd.DataFrame({"business_id":d.loc[use,"business_id"].to_numpy(),
                        **common,"fold":f[use],"observed":y,"late":alt,
                        "return_month":delay[use] if task=="after" else np.zeros(len(y),int)})
                for tag,prob in scores.items():
                    rows[tag]=prob
                    rank_only=tag in ("v3_return","last_date")
                    results.append(dict(**common,model=tag,n=len(y),events=int(y.sum()),actual=y.mean(),
                        mean=np.nan if rank_only else prob.mean(),
                        brier=np.nan if rank_only else np.mean((prob-y)**2),
                        auc=metric(y,prob)["AUC"] if tag!="base_rate" else np.nan))
                    if tag=="base_rate":
                        continue
                    for share in (.10,.20,.30):
                        picked=selection(y,prob,share)
                        capacity.append(dict(**common,model=tag,events=y.sum(),**picked,
                                            late_hits=selection(alt,prob,share)["hits"]))
                records.append(rows)
    report("persistence",results)
    report("persistence_capacity",capacity)
    report("training_windows",history)
    pd.concat(records,ignore_index=True).to_csv(CACHE/"persistence.csv.gz",index=False,compression="gzip")
    print(pd.DataFrame(results).query("split=='store_fold' and model!='base_rate'").pivot(
        index=["task","gap"],columns="model",values="auc").round(4).to_string())


if __name__=="__main__":
    run()
