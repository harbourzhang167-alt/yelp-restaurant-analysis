"""Empirical annual transitions in fixed cohorts. No absorbing closure assumption."""
import numpy as np
import pandas as pd
from activity import panel,load_activity,report,FIRST,LAST,CACHE

STATES=("active","other","quiet","return")


def classify(review,other,prev):
    # Every store belongs to one state each year. Return requires a review-free prior year.
    return np.where(review,np.where(prev,0,3),np.where(other,1,2)).astype("int8")


def run():
    p=panel()
    ids,data=load_activity()
    counts={key:block[0].reshape(len(ids),-1,12).sum(axis=2) for key,block in data.items()}
    flows,stocks,totals,durations,paths,spells=[],[],[],[],[],[]
    for start in [2015,2016,2018]:
        # Membership is fixed before the first outcome year. Never reapply the V3 entry rule.
        base=p.loc[p.target_year==start,"business_id"].to_numpy()
        ix=ids.get_indexer(base)
        assert ix.min()>=0 and len(np.unique(ix))==len(base)
        rv=counts["r"][ix,start-FIRST-1:]>0
        aux=(counts["c"][ix,start-FIRST:]+counts["t"][ix,start-FIRST:])>0
        assert rv[:,0].all()
        states=classify(rv[:,1:],aux,rv[:,:-1])
        chain=np.zeros((4,4),dtype=int)
        run_length=np.zeros(len(ix),int)
        previously=np.zeros(len(ix),bool)
        ever_gap=np.zeros(len(ix),bool)
        ever_return=np.zeros(len(ix),bool)
        repeated=np.zeros(len(ix),bool)
        row=pd.DataFrame({"business_id":base})
        for j,t in enumerate(range(start,LAST+1)):
            z=states[:,j]
            row[str(t)]=z
            assert len(z)==len(base)
            ever_gap|=(z==1)|(z==2)
            repeated|=ever_return&((z==1)|(z==2))
            ever_return|=z==3
            previously|=np.isin(z,[1,2])
            assert not ((z==3)&~previously).any()
            run_length=np.where(np.isin(z,[1,2]),run_length+1,0)
            for a,name in enumerate(STATES):
                stocks.append(dict(cohort=start,year=t,state=name,count=int((z==a).sum()),
                                   total=len(base),share=(z==a).mean()))
            if t==LAST:
                continue
            nxt=states[:,j+1]
            mat=np.bincount(4*z+nxt,minlength=16).reshape(4,4)
            chain+=mat
            for a,src in enumerate(STATES):
                n=mat[a].sum()
                for b,dst in enumerate(STATES):
                    flows.append(dict(cohort=start,year=t,origin=src,destination=dst,
                                    n=n,count=mat[a,b],rate=mat[a,b]/n if n else np.nan))
            for a in (1,2):
                for length in (1,2,3):
                    mask=(z==a)&(np.minimum(3,run_length)==length)
                    if mask.any():
                        durations.append(dict(cohort=start,year=t,state=STATES[a],gap_years=length,
                              n=int(mask.sum()),returns=int((nxt[mask]==3).sum())))
            if start==2015 and t>=2016:
                for a in (0,3):
                    g=z==a
                    spells.append(dict(year=t,origin=STATES[a],n=int(g.sum()),
                                  next_gap=int(np.isin(nxt[g],[1,2]).sum())))
        for a,src in enumerate(STATES):
            n=chain[a].sum()
            for b,dst in enumerate(STATES):
                totals.append(dict(cohort=start,origin=src,destination=dst,n=n,count=chain[a,b],
                                   rate=chain[a,b]/n))
        assert chain.sum()==len(ix)*(LAST-start)
        paths.append(dict(cohort=start,n=len(base),ever_gap=ever_gap.sum(),ever_return=ever_return.sum(),
                          gap_after_return=repeated.sum(),never_gap=(~ever_gap).sum(),
                          gap_without_observed_return=(ever_gap&~ever_return).sum()))
        if start==2015:
            row.to_csv(CACHE/"trajectories.csv.gz",index=False,compression="gzip")
            print("2015 cohort",paths[-1])
            print("Transition counts in state order",STATES)
            print(chain)
    for name,records in [("states",stocks),("flows",flows),("transitions",totals),
                          ("duration",durations),("paths",paths),("relapse",spells)]:
        report(name,records)


if __name__=="__main__":
    run()
