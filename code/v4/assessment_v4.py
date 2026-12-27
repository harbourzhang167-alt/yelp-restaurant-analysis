"""Operational return-month quotas, paired error checks and the first unverified alert batch."""
import numpy as np
import pandas as pd
from activity import V3,CACHE,report,read
from landmarks import interval
from backtest import selection


def run():
    saved=pd.read_csv(CACHE/"persistence.csv.gz",float_precision="round_trip")
    rows,contrasts,summary=[],[],[]
    for (split,task),g in saved.groupby(["split","task"]):
        if task=="after":
            for gap,cohort in g.groupby("gap"):
                for name in ("first_month","gap_features"):
                    for share in (.10,.20,.30):
                        picked=hits=late_hits=0
                        for _,batch in cohort.groupby("return_month"):
                            prob=batch[name].to_numpy()
                            m=selection(batch.observed.to_numpy(),prob,share)
                            picked+=m["selected"]
                            hits+=m["hits"]
                            late_hits+=selection(batch.late.to_numpy(),prob,share)["hits"]
                        rows.append(dict(split=split,gap=gap,model=name,share=share,
                                         n=len(cohort),months=cohort.return_month.nunique(),
                                         selected=picked,hits=hits,late_hits=late_hits))
        name="durable" if task=="joint" else "first_month"
        y=g.observed.to_numpy()
        for ref in (["base_rate"] if task=="joint" else ["base_rate","gap_features"]):
            delta=(g[name].to_numpy()-y)**2-(g[ref].to_numpy()-y)**2
            avg,lo,hi=interval(delta,g.business_id)
            contrasts.append(dict(task=task,split=split,model=name,ref=ref,
                n=len(g),stores=g.business_id.nunique(),delta_brier=avg,low=lo,high=hi))
    for (task,split,name),g in read("persistence").groupby(["task","split","model"]):
        summary.append(dict(task=task,split=split,model=name,n=g.n.sum(),events=g.events.sum(),
                     actual=g.events.sum()/g.n.sum(),annual_auc=np.average(g.auc,weights=g.n),
                     brier=np.average(g.brier,weights=g.n)))
    report("monthly_review",rows)
    report("persistence_delta",contrasts)
    report("persistence_summary",summary)
    # Replay an end-2021 origin. No 2022 labels or later batches are inferred.
    forecast=pd.read_csv(V3/"private/silent_2022.csv.gz",float_precision="round_trip")
    assert forecast.status.eq("unverified").all() and forecast.as_of.eq("2021-12-31").all()
    assert forecast.recent2.is_monotonic_decreasing and forecast.business_id.is_unique
    plan=[]
    for pct in (5,10,20):
        slots=(len(forecast)*pct+99)//100
        first=slots//2
        plan.append(dict(as_of="2021-12-31",target_year=2022,budget_pct=pct,candidate_n=len(forecast),
                         total_slots=slots,first_batch=first,march_reserved=slots-first,
                         status="unverified"))
        forecast["first_"+str(pct)]=forecast["rank"]<=first
    report("allocation_plan",plan)
    cols=["business_id","as_of","outcome_year","recent2","rank","first_5","first_10","first_20","status"]
    forecast.loc[forecast.first_20,cols].to_csv(CACHE/"initial_2022.csv.gz",compression="gzip",index=False)
    print("Return-month checks",len(rows),"First batch plan",plan[1])


if __name__=="__main__":
    run()
