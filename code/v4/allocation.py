"""Reallocate fixed annual review capacity across as-of dates, without refunds."""
import numpy as np
import pandas as pd
from activity import CACHE,report
from budget import choose

SCHEDULES={"january":(1,0,0,0),"march":(1,1,0,0),
           "june":(1,0,1,0),"september":(1,0,0,1),
           "quarterly":(1,1,1,1),"march_only":(0,1,0,0),
           "june_only":(0,0,1,0),"september_only":(0,0,0,1)}
DATES=(0,3,6,9)


def allocate(scores,slots,schedule):
    """Missing scores are ineligible. A selected store consumes one place for the year."""
    weights=np.asarray(schedule)
    if len(weights)!=4 or weights.min()<0 or weights.sum()==0 or slots<0:
        raise ValueError("Invalid budget")
    quotas=np.diff(np.r_[0,(weights.cumsum()*slots)//weights.sum()])
    taken=np.full(len(scores),-1,dtype=int)
    for j,(m,q) in enumerate(zip(DATES,quotas)):
        available=np.isfinite(scores[:,j])&(taken<0)
        selected=choose(scores[:,j],available,min(int(q),int(available.sum())))
        assert not (selected&(taken>=0)).any()
        taken[selected]=m
    return taken


def evaluate(frames):
    summaries,groups,files=[],[],[]
    for (split,t),d in frames.items():
        scores=d[["p0","p3","p6","p9"]].to_numpy()
        y=d.observed.to_numpy(int)
        assert d.business_id.is_unique and np.isfinite(scores[:,0]).all()
        assert (np.diff(np.isfinite(scores).astype(int),axis=1)<=0).all()
        assert np.array_equal(np.isfinite(scores[:,3])|(y==0),np.ones(len(y),bool))
        for pct in (5,10,20):
            slots=(len(y)*pct+99)//100
            for name,weights in SCHEDULES.items():
                batch=allocate(scores,slots,weights)
                chosen=batch>=0
                hits=chosen&(y==1)
                selected=int(chosen.sum())
                rec=dict(split=split,year=t,budget_pct=pct,schedule=name,
                         candidate_n=len(y),events=int(y.sum()),slots=slots,selected=selected,
                         unused=slots-selected,hits=int(hits.sum()),errors=int(selected-hits.sum()),
                         precision=hits.sum()/selected,recall=hits.sum()/y.sum(),
                         slot_months=int((12-batch[chosen]).sum()),hit_months=int((12-batch[hits]).sum()))
                for m in DATES:
                    rec["picked_"+str(m)]=int((batch==m).sum())
                summaries.append(rec)
                if pct==10:
                    d["batch_"+name]=batch
                    if name in ("january","march","june","quarterly"):
                        for flag in (False,True):
                            g=d.prior_check.eq(flag).to_numpy()
                            groups.append(dict(split=split,year=t,schedule=name,prior_check=flag,
                                          n=int(g.sum()),events=int(y[g].sum()),selected=int(chosen[g].sum()),
                                          hits=int(hits[g].sum())))
        files.append(d)
    report("schedules",summaries)
    report("coverage",groups)
    pd.concat(files,ignore_index=True).to_csv(CACHE/"alerts.csv.gz",index=False,compression="gzip")


def run():
    df=pd.read_csv(CACHE/"year_scores.csv.gz",float_precision="round_trip")
    evaluate({(s,t):g.reset_index(drop=True) for (s,t),g in df.groupby(["split","year"])})


if __name__=="__main__":
    run()
