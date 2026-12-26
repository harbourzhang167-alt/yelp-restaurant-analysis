"""V3. Reconcile activity dates and construct year-end cohorts, including a scoring-only origin."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import v2
from regression import fit_apply,metric

OUT=v2.ROOT/"analysis"/"out_v3"
TABLES=OUT/"tables"
PRIVATE=OUT/"private"
CHARTS=OUT/"charts"
YEAR0, END=2005,2021
YEAR_N=END-YEAR0+1
TRIALS=list(range(2018,END+1))


def write(name,table):
    if set(table.columns)&{"business_id","user_id","review_id","name","text","store","address","latitude","longitude"}:
        raise ValueError("Record fields must stay under private/")
    TABLES.mkdir(exist_ok=True,parents=True)
    table.to_csv(TABLES/(name+".csv"),index=False,encoding="utf-8-sig",float_format="%.12g",lineterminator="\n")


def read(name):
    return pd.read_csv(TABLES/(name+".csv"))


def review_years():
    q=v2.read_source("restaurant_quarterly_trajectory",
        ["business_id","review_quarter","quarterly_review_count"])
    q["date"]=pd.to_datetime(q.review_quarter)
    q=q[q.date.dt.year<=END].copy()
    q["year"]=q.date.dt.year
    q["quarter"]=q.date.dt.quarter
    a=q.groupby(["business_id","year"]).agg(
        count=("quarterly_review_count","sum"),active=("quarter","size"),last=("quarter","max"))
    a["history"]=a.groupby(level=0)["count"].cumsum()
    a=a.reset_index()
    a["age"]=a.year-a.groupby("business_id").year.transform("min")
    prev=a[["business_id","year","count"]].copy()
    prev["year"]+=1
    nxt=a[["business_id","year","count"]].rename(columns={"count":"next"})
    nxt["year"]-=1
    p=(a.merge(prev,on=["business_id","year"],suffixes=("","_prev"),validate="1:1")
       .merge(nxt,on=["business_id","year"],how="left",validate="1:1"))
    p=p[p.year.between(2007,END)&p.history.ge(5)].copy()
    p["log_volume"]=np.log1p(p["count"])
    p["volume_change"]=p.log_volume-np.log1p(p.count_prev)
    p["silent"]=np.where(p.year<END,p.next.isna().astype(float),np.nan)
    return p


def load_event(table,datecol,key,stores):
    """Accumulate month counts and last dates in memory. No row-level cache."""
    n=len(stores)*YEAR_N
    counts=np.zeros(n*12,dtype=np.int32)
    last=np.full(n,-1,dtype=np.int32)
    rows=partial=0
    lo,hi=pd.Timestamp.max,pd.Timestamp.min
    for block in pd.read_csv(v2.D/f"bdao_group4.{table}.csv",usecols=["business_id",datecol],chunksize=600000):
        date=block[datecol]
        if key=="c":
            dt=pd.to_datetime(date.astype("int64"),unit="s")
        else:
            dt=pd.to_datetime(date,format="ISO8601")
        assert dt.notna().all()
        lo=min(lo,dt.min())
        hi=max(hi,dt.max())
        rows+=len(block)
        ix=stores.get_indexer(block.business_id)
        assert ix.min()>=0
        year=dt.dt.year.to_numpy()-YEAR0
        assert year.min()>=0
        ok=year<YEAR_N
        partial+=int((~ok).sum())
        j=ix[ok]*YEAR_N+year[ok]
        month=dt.dt.month.to_numpy()[ok]-1
        day=dt.to_numpy(dtype='datetime64[D]').astype(np.int32)[ok]
        np.add.at(counts,j*12+month,1)
        np.maximum.at(last,j,day)
    counts=counts.reshape(-1,YEAR_N,12)
    assert counts.sum()+partial==rows
    assert hi>=pd.Timestamp('2021-12-31') and hi<pd.Timestamp('2022-04-01')
    print(key,rows,lo,hi,partial,flush=True)
    return counts,last.reshape(-1,YEAR_N),dict(stream=key,table=table,records=rows,
             first=lo.isoformat(),last=hi.isoformat(),excluded_2022=partial,usable=rows-partial)

def build():
    stores=v2.read_source("cleaned_restaurants",["business_id","state","city"])
    ids=pd.Index(stores.business_id)
    assert len(stores)==52286 and ids.is_unique
    area=v2.city_key(stores)
    p=review_years()
    ix=ids.get_indexer(p.business_id)
    assert ix.min()>=0
    p["location"]=area.iloc[ix].to_numpy()
    p["target_year"]=p.year+1
    y=p.year.to_numpy()-YEAR0
    known=y+1<YEAR_N
    forward=np.minimum(y+1,YEAR_N-1)
    day_end=pd.to_datetime(p.year.astype(str)+"-12-31").to_numpy('datetime64[D]').astype(np.int32)
    audits=[]
    for table,date,key in [("final_performance_master","review_date","r"),
                            ("cleaned_checkin_expanded","checkin_timestamp","c"),
                            ("yelp_tips","date","t")]:
        counts,last,audit=load_event(table,date,key,ids)
        audits.append(audit)
        total=counts.sum(axis=2)
        if key=="r":
            q=v2.read_source("restaurant_quarterly_trajectory",["business_id","review_quarter","quarterly_review_count"])
            q["period"]=pd.to_datetime(q.review_quarter).dt.to_period("Q")
            q=q[q.period.dt.year<=END]
            i=ids.get_indexer(q.business_id)
            assert i.min()>=0 and not q.duplicated(["business_id","period"]).any()
            qt=counts.reshape(len(ids),YEAR_N,4,3).sum(axis=3)
            assert int((qt>0).sum())==len(q)
            np.testing.assert_array_equal(qt[i,q.period.dt.year-YEAR0,q.period.dt.quarter-1],q.quarterly_review_count)
            np.testing.assert_array_equal(total[ix,y],p['count'])
            np.testing.assert_array_equal(total[ix[known],y[known]+1]==0,p.silent[known])
            print("Quarterly counts reconciled",len(q),flush=True)
        curr=total[ix,y]
        prev=total[ix,y-1]
        p[key+"_now"]=curr
        p[key+"_log"]=np.log1p(curr)
        p[key+"_change"]=np.log1p(curr)-np.log1p(prev)
        p[key+"_months"]=(counts[ix,y,:]>0).sum(axis=1)
        p[key+"_q4"]=np.log1p(counts[ix,y,9:].sum(axis=1))
        p[key+"_days"]=np.where(curr>0,day_end-last[ix,y],366)
        assert p[key+"_days"].between(0,366).all()
        p[key+"_seen"]=(curr>0).astype(int)
        # These later dates are never predictors of the initial gap.
        p[key+"_newest"]=last[ix,y]
        p[key+"_gap_date"]=np.where(known,last[ix,forward],-1)
        p[key+"_next"]=np.where(known,total[ix,forward],np.nan)
        p[key+"_next_h2"]=np.where(known,counts[ix,forward,6:].sum(axis=1),np.nan)
        p[key+"_next_q4"]=np.where(known,counts[ix,forward,9:].sum(axis=1),np.nan)
        p[key+"_later"]=np.where(y+2<YEAR_N,total[ix,np.minimum(y+2,YEAR_N-1)],np.nan)
    manifest=json.loads((v2.D/"_manifest.json").read_text(encoding="utf-8-sig"))
    expected={t["table"].split(".")[-1]:int(t["rows"]) for t in manifest["tables"]}
    for row in audits:
        if row["records"]!=expected[row["table"]]:
            raise ValueError("Source record count changed")
    write("inputs",pd.DataFrame(audits))
    p["latest_before"]=p[["r_newest","t_newest","c_newest"]].max(axis=1)
    p["latest_at_gap"]=p[["latest_before","t_gap_date","c_gap_date"]].max(axis=1)
    gap_end=pd.to_datetime(p.target_year.astype(str)+"-12-31").to_numpy("datetime64[D]").astype(np.int32)
    assert (p.latest_before<=day_end).all() and (p.latest_at_gap<=gap_end).all()
    p["gap_wait"]=gap_end-p.latest_at_gap
    p["gap_c_days"]=np.where(p.c_next.gt(0),gap_end-p.c_gap_date,366)
    p["gap_t_days"]=np.where(p.t_next.gt(0),gap_end-p.t_gap_date,366)
    p["other"]=(p.c_next+p.t_next)>0
    p["other_h2"]=(p.c_next_h2+p.t_next_h2)>0
    p["other_q4"]=(p.c_next_q4+p.t_next_q4)>0
    p["quiet"]=(p.r_next+p.c_next+p.t_next==0).astype(int)
    assert not p.duplicated(["business_id","target_year"]).any()
    return p

def describe(p):
    flow=[];rebound=[];strata=[]
    for yr in TRIALS:
        f=p[p.target_year==yr]
        g=f[f.silent==1]
        flow.append(dict(year=yr,n=len(f),no_reviews=len(g),rate=len(g)/len(f),with_checkins=(g.c_next>0).sum(),
            with_tips=(g.t_next>0).sum(),other=g.other.sum(),other_rate=g.other.mean(),no_signals=g.quiet.sum(),
            other_h2=g.other_h2.sum(),other_q4=g.other_q4.sum(),multi_event=((g.c_next+g.t_next)>=2).sum()))
        if yr==END:
            assert g.r_later.isna().all()
            continue
        assert g.r_later.notna().all()
        for label,idx in [('all',g.silent==1),('other',g.other),('none',~g.other),('late',g.other_h2)]:
            sub=g[idx]
            rebound.append(dict(year=yr,signal=label,n=len(sub),back=(sub.r_later>0).sum(),
                         rate=(sub.r_later>0).mean(),two_plus=(sub.r_later>=2).sum(),
                         any_later=((sub.r_later+sub.c_later+sub.t_later)>0).sum()))
        for band,sub in g.groupby(pd.cut(g.r_now,[0,2,5,10,np.inf],labels=['1-2','3-5','6-10','11+']),observed=True):
            for flag,w in sub.groupby("other"):
                strata.append(dict(year=yr,prior_reviews=band,any_signal=flag,n=len(w),back=(w.r_later>0).sum()))
    for k,rows in [('silence',flow),('return',rebound),('strata',strata)]:
        t=pd.DataFrame(rows)
        write(k,t)
        if k!='strata':print(t.round(4).to_string(index=False),flush=True)

def folds_for(p):
    # Reproduce the V2 store split exactly. Keep the same folds in all variations.
    p=p[p.target_year<=END]
    ids=np.sort(p.business_id.unique())
    store=pd.Series(np.random.default_rng(2026).permutation(len(ids))%5,index=ids)
    loc=np.sort(p.location.unique())
    by_place=pd.Series(np.random.default_rng(2026).permutation(len(loc))%5,index=loc)
    assert p.location.notna().all()
    return p.business_id.map(store),p.location.map(by_place)

def detail(p):
    sub=p[(p.target_year>=2018)&(p.target_year<=2020)&p.silent.eq(1)].copy()
    assert sub.business_id.is_unique
    sub["back"]=sub.r_later.gt(0).astype(int)
    sub["back2"]=sub.r_later.ge(2).astype(int)
    sub["when"]=np.select([~sub.other,~sub.other_h2,~sub.other_q4],["none","H1_only","last_Q3"],default="last_Q4")
    sub["stream"]=np.select([(sub.c_next>0)&(sub.t_next>0),sub.c_next>0,sub.t_next>0],
                           ["both","checkin_only","tip_only"],default="none")
    sub["prior_count"]=pd.cut(sub.r_now,[0,1,2,5,10,np.inf],labels=False)
    sub["prior_check"]=pd.cut(sub.c_now,[-1,0,2,10,np.inf],labels=False)
    sub["elapsed"]=pd.cut(sub.age,[-1,2,5,100],labels=False)
    sub["prior_mode"]=np.where(sub.c_now>0,"prior_checkin","no_prior_checkin")
    for col in ["when","stream","prior_mode"]:
        keys=[col] if col!="prior_mode" else [col,"other"]
        tab=sub.groupby(keys).agg(n=("back","size"),back=("back","sum"),rate=("back","mean"),back2=("back2","sum")).reset_index()
        write(col,tab)
        print(tab.to_string(index=False))
    # Exact stratification. Weight both rates by all records in the common strata.
    adjustments=[]
    for label,cols in [
        ("year",["target_year"]),
        ("prior activity",["target_year","prior_count","last","prior_check","elapsed"]),
        ("city and prior activity",["target_year","location","prior_count","last","prior_check","elapsed"])]:
        a=sub.groupby(cols+["other"]).back.agg(["size","mean"]).unstack("other").dropna()
        wt=a["size"].sum(axis=1)
        treated,control=[np.average(a[("mean",flag)],weights=wt) for flag in (True,False)]
        adjustments.append(dict(strata=label,groups=len(wt),covered=int(wt.sum()),share=wt.sum()/len(sub),
                              other=treated,none=control,difference=treated-control))
    write("adjusted",pd.DataFrame(adjustments))
    cities=[]
    for loc,f in sub.groupby("location"):
        a=f[f.other];b=f[~f.other]
        if min(len(a),len(b))<30: continue
        city=loc.split("|")[1]
        cities.append(dict(city=city,region=loc.split("|")[0],n=len(f),n_signal=len(a),n_none=len(b),
                     with_signal=a.back.mean(),without=b.back.mean(),diff=a.back.mean()-b.back.mean()))
    write("markets",pd.DataFrame(cities).sort_values('n',ascending=False))
    print("eligible markets",len(cities),"positive gaps",sum(x["diff"]>0 for x in cities))
    a,b=[sub[sub.other.eq(x)] for x in [True,False]]
    rng=np.random.default_rng(412)
    estimates=[]
    for outcome_col in ['back','back2']:
        x=a[outcome_col].mean(); y=b[outcome_col].mean()
        delta=rng.binomial(len(a),x,30000)/len(a)-rng.binomial(len(b),y,30000)/len(b)
        lo,hi=np.quantile(delta,[.025,.975])
        estimates.append(dict(target=outcome_col,n1=len(a),n0=len(b),p1=x,p0=y,diff=x-y,low=lo,high=hi,ratio=x/y))
    write("effect_sizes",pd.DataFrame(estimates))


def prepare():
    PRIVATE.mkdir(exist_ok=True,parents=True)
    p=build()
    p["store_fold"],p["city_fold"]=folds_for(p)
    observed=p[p.target_year<=END]
    assert observed[["store_fold","city_fold"]].notna().all().all()
    assert observed.groupby("business_id").store_fold.nunique().max()==1
    assert observed.groupby("location").city_fold.nunique().max()==1
    assert observed.groupby("business_id").location.nunique().max()==1
    describe(observed)
    detail(observed)
    for source,field in [("c","c"),("t","t")]:
        for suffix in ("","_h2","_q4"):
            p["gap_"+field+suffix]=np.log1p(p[source+"_next"+suffix])
        p["gap_"+field+"_seen"]=p[source+"_next"].gt(0).astype(int)
    p["back"]=np.where(p.silent.eq(1)&p.r_later.notna(),p.r_later.gt(0).astype(float),np.nan)
    assert p[p.year==END].silent.isna().all()
    assert p.loc[p.target_year>=END,"back"].isna().all()
    # This file is local to the private working copy. Training uses explicit feature lists.
    p.to_csv(PRIVATE/"panel.csv.gz",index=False,compression={"method":"gzip","compresslevel":2})
    print("Panel ready",len(p),"rows. Last complete origin",END)


if __name__=="__main__":
    prepare()
