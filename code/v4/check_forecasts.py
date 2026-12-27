"""Cross-check the rolling analyses against the V3 outputs and independent date counts."""
import re
import numpy as np
import pandas as pd
from activity import read, panel, load_activity, V3, HERE, FIRST

EXPECTED = dict(source_audit=3,landmarks=168,new_signals=42,paired_brier=12,risk_sets=21,
                return_counts=6,follow_up=4,delayed_returns=6,return_quality=8,
                totals=112,budget=440,june_calibration=84,june_contrasts=16,
                june_ranking=112,timing_values=104,past_only=24)


def equal(a,b):
    np.testing.assert_allclose(a,b,atol=2e-9,rtol=1e-9,equal_nan=False)


def run():
    for name,n in EXPECTED.items():
        frame=read(name)
        assert len(frame)==n and not frame.duplicated().any(),name
        assert not set(frame)&{"business_id","user_id","review_id","text","name","address"}
        text=(HERE/"tables"/(name+".csv")).read_text(encoding="utf-8-sig")
        assert not re.search(r'(?<![\w-])(?=[\w-]{0,21}[A-Z])(?=[\w-]{0,21}\d)[a-zA-Z0-9_-]{22}(?![\w-])',text)
    p=panel()
    ids,data=load_activity()
    for key,(counts,last) in data.items():
        audit=read("source_audit").set_index("stream").loc[key]
        assert counts.sum()==audit.through_2021 and (counts>0).sum()==audit.active_months
        assert counts.sum()+audit.dropped_2022==audit.total
        pos=ids.get_indexer(p.business_id)
        annual=counts.reshape(len(ids),-1,12).sum(axis=2)
        equal(annual[pos,p.year.to_numpy()-FIRST],p[key+"_now"].to_numpy())
        assert (last[0,:].shape[0]==counts.shape[1]) and last.max()<np.datetime64("2022-01-01","D").astype(int)
    print("Matched V3 activity counts in all 269,836 panel rows across three streams.")
    risks=read("risk_sets")
    sig=read("new_signals").groupby(["task","month","year"])[["n","events"]].sum()
    for row in risks.itertuples():
        a=sig.loc[row.task,row.month,row.year]
        assert row.original_n==row.reviewed+row.unresolved and a.n==row.unresolved and a.events==row.events
        if row.task=="silent":
            assert row.known_events==0
        else:
            assert row.known_events==row.reviewed
    left=read("landmarks")
    assert not left.duplicated(["split","task","month","year","method"]).any()
    assert left.auc.between(0,1).all()
    for pct in (10,20,30):
        slots=left[f"slots{pct}"]
        equal(slots,np.ceil(left.n*(pct/100)))
        assert (left[f"hits{pct}"]<=np.minimum(slots,left.events)+1e-8).all()
    # Recompute the first return month using the first positive index per row.
    gaps=p[p.target_year.between(2018,2020)&p.silent.eq(1)]
    reviews=data["r"][0]
    result=[]
    for row in gaps.itertuples():
        history=reviews[ids.get_loc(row.business_id),(row.target_year+1-FIRST)*12:]
        positive=np.flatnonzero(history)
        returned=len(positive)>0 and positive[0]<12
        assert int(returned)==row.back
        if returned and row.target_year<=2019:
            times=positive-positive[0]
            follow=times[(times>0)&(times<=12)]
            result.append((len(follow)==0,len(set((follow-1)//3))>=2,(follow>=7).any()))
    follow=read("follow_up")
    assert len(result)==follow.returned.sum()==1410
    equal(np.array(result).sum(0),follow[["no_more","two_blocks","months_7_12"]].sum().to_numpy())
    ret=read("return_counts")
    bygap=ret.groupby("gap").sum()
    actual=read("delayed_returns").query("year_after==1").set_index("gap")
    equal(bygap.returned,actual.first_return)
    equal([ret.n.sum(),ret.returned.sum(),ret.one.sum()],[9939,2893,1337])
    for m,col in zip([3,6,9],["by_march","by_june","by_september"]):
        f=risks.query("task=='back' and month==@m").sort_values("year")
        equal(f.reviewed.to_numpy(),bygap[col].to_numpy())
    print("Verified return dates, follow-up windows and all 21 risk sets.")
    b=read("budget")
    equal(b.jan_slots+b.later_slots,b.slots)
    equal(b.early_hits+b.later_hits,b.total_hits)
    equal(b.total_hits+b.false_alarms,b.slots)
    equal(b.hit_months,b.early_hits*12+b.later_hits*(12-b.month))
    assert (b.total_hits<=b.events).all() and (b.early_hits<=b.jan_slots).all() and (b.later_hits<=b.later_slots).all()
    assert b.groupby(["split","month","jan_pct","method"]).slots.sum().eq(11537).all()
    old=pd.read_csv(V3/"tables/capacity.csv").query("target=='silent' and share==.1 and model=='recent2'")
    for r in old.itertuples():
        f=b[(b.split==r.split)&(b.year==r.outcome)&(b.jan_pct==100)]
        assert len(f)>0 and f.total_hits.eq(r.hits).all() and f.slots.eq(r.selected).all()
    j=read("june_ranking")
    jc=read("june_calibration")
    assert j.hits.le(j.slots).all()
    c=b.query("month==6 and jan_pct==50")
    match=c.merge(j,on=["split","year","method"],validate="1:1")
    assert len(match)==len(c) and match.hits.eq(match.total_hits).all()
    for sub in [jc.query("method=='flat'"),jc.query("method=='adjusted'")]:
        equal(sub.annual_est.to_numpy(),jc.query("method=='flat'").annual_est.to_numpy())
    equal(jc.annual_est-jc.observed,jc.annual_bias)
    q=left.query("month==6 and task=='silent' and method in ['conditional','updated']")
    cross=q.merge(jc,on=["year","method","split"],validate="1:1")
    assert len(cross)==len(q)
    for key in ["n","brier","auc"]:
        equal(cross[key+"_x"],cross[key+"_y"])
    equal(cross.revised,cross.annual_est)
    plan=read("past_only")
    assert (plan.last_used<plan.year).all()
    assert read("timing_values").query("rank==1").shape[0]==8
    for r in plan.itertuples():
        sub=b[(b.split==r.split)&(b.year==r.year)&(b.method=="updated")&
              (b.month==(r.update or 3))&(b.jan_pct==r.jan_pct)]
        assert len(sub)==1 and int(sub.total_hits.iloc[0])==r.hits
        equal(r.weighted_hits,(sub.early_hits+sub.later_hits*((12-sub.month)/12)**r.power).iloc[0])
    print("Verified 440 budget comparisons, rolling choices, June forecasts and V3 baseline.")


if __name__=="__main__":
    run()
