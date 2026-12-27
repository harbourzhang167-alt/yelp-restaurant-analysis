"""Observe each recovered store for a full year starting after the return month."""
import numpy as np
import pandas as pd
from activity import load_activity,panel,report,window,FIRST,LAST,V3


def run():
    ids,data = load_activity()
    p = panel()
    sample = p[p.target_year.between(2018,2020)&p.silent.eq(1)].reset_index(drop=True)
    assert sample.business_id.is_unique
    ix = ids.get_indexer(sample.business_id)
    starts = (sample.target_year.to_numpy()+1-FIRST)*12
    reviews = window(data["r"][0],ix,starts,12)
    sample["returned"] = reviews.sum(axis=1)>0
    np.testing.assert_array_equal(sample.returned,sample.back)
    sample["one"] = reviews.sum(axis=1)==1
    sample["multi_month"] = (reviews>0).sum(axis=1)>=2
    sample["first_month"] = np.where(sample.returned,(reviews>0).argmax(axis=1)+1,0)
    for m in (1,3,6,9,12):
        np.testing.assert_array_equal(sample.first_month.between(1,m),reviews[:,:m].sum(axis=1)>0)
    rows = []
    for (gap,flag),f in sample.groupby(["target_year","other"]):
        rows.append(dict(gap=gap,signal=flag,n=len(f),returned=f.returned.sum(),
                         one=f.one.sum(),multiple_months=f.multi_month.sum(),
                         by_march=f.first_month.between(1,3).sum(),
                         by_june=f.first_month.between(1,6).sum(),
                         by_september=f.first_month.between(1,9).sum()))
    report("return_counts",rows)
    # Uniform follow-up. All 2018 and 2019 gaps can be followed even for December returns.
    complete = sample.target_year.le(LAST-2)
    f = sample[complete&sample.returned].copy()
    after = starts[f.index]+f.first_month.to_numpy()
    assert (after+11).max() < data["r"][0].shape[1]
    follow = window(data["r"][0],ix[f.index],after,12)
    f["blocks"] = (follow.reshape(len(f),4,3).sum(axis=2)>0).sum(axis=1)
    f["more"] = f.blocks.gt(0)
    f["spread"] = f.blocks.ge(2)
    f["late"] = follow[:,6:].sum(axis=1)>0
    rows = []
    for (gap,flag),sub in f.groupby(["target_year","other"]):
        total = ((sample.target_year==gap)&(sample.other==flag)).sum()
        rows.append(dict(gap=gap,signal=flag,eligible=total,returned=len(sub),
                         no_more=(~sub.more).sum(),more=sub.more.sum(),two_blocks=sub.spread.sum(),
                         months_7_12=sub.late.sum()))
    report("follow_up",rows)
    print("Return cohorts",len(sample),sample.returned.sum(),sample.one.sum())
    print("Full follow up",len(f),f.more.sum(),f.spread.sum(),f.late.sum())
    # Score the exact same V3 shortlist against stronger endpoints.
    scores = pd.read_csv(V3/"private/holdouts.csv.gz",float_precision="round_trip")
    scores = scores[(scores.target=="back")&(scores.split=="store_fold")].set_index("business_id")
    s = sample[complete].copy()
    s["v3"] = scores.loc[s.business_id,"raw"].to_numpy()
    s["two_blocks"] = s.index.isin(f[f.spread].index)
    s["more"] = s.index.isin(f[f.more].index)
    s["months_7_12"] = s.index.isin(f[f.late].index)
    quality=[]
    for gap,g in s.groupby("target_year"):
        for pct in (10,20,30,100):
            k = int(np.ceil(len(g)*pct/100))
            top = g.nlargest(k,"v3")
            quality.append(dict(gap=gap,budget=pct,n=k,returned=top.returned.sum(),
                                more=top.more.sum(),two_blocks=top.two_blocks.sum(),
                                months_7_12=top.months_7_12.sum()))
    report("return_quality",quality)
    delayed=[]
    for gap,g in sample.groupby("target_year"):
        years = LAST-gap
        all_r = window(data["r"][0],ix[g.index],starts[g.index],years*12)
        first = np.where(all_r.sum(axis=1)>0,(all_r>0).argmax(axis=1)//12+1,0)
        np.testing.assert_array_equal(first==1,g.returned)
        for k in range(1,years+1):
            np.testing.assert_array_equal((first>0)&(first<=k),all_r[:,:12*k].sum(axis=1)>0)
            delayed.append(dict(gap=gap,year_after=k,n=len(g),first_return=(first==k).sum(),
                                returned_so_far=((first>0)&(first<=k)).sum()))
    report("delayed_returns",delayed)


if __name__=="__main__":
    run()
