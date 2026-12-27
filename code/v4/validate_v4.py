"""Validate the V4 release, with an aggregate-only mode for the public repository."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import re
import numpy as np
import pandas as pd
from docx import Document
from PIL import Image
import activity
from activity import CACHE,read
from check_forecasts import EXPECTED,equal
from allocation import DATES,SCHEDULES

SHAPES=dict(EXPECTED,allocation_plan=3,coverage=64,duration=66,flows=224,monthly_review=48,
            paths=3,persistence=56,persistence_capacity=120,persistence_delta=6,
            persistence_summary=14,relapse=10,schedules=192,states=68,training_windows=80,transitions=48)


def check(test,detail):
    if not test:
        raise ValueError(detail)


def verify_aggregates():
    for name,n in SHAPES.items():
        frame=read(name)
        check(len(frame)==n and not frame.duplicated().any(),name)
        check(not set(frame)&{"business_id","user_id","review_id","address","text","store",
                              "name","phone","latitude","longitude","email"},name+" private columns")
        check(not np.isinf(frame.select_dtypes(include=np.number).to_numpy()).any(),name+" infinity")
    s=read("schedules")
    key=["split","year","budget_pct","schedule"]
    check(not s.duplicated(key).any(),"Duplicate schedule")
    equal(s.slots,s.selected+s.unused)
    equal(s.selected,s.hits+s.errors)
    equal(s.hits,s.precision*s.selected)
    equal(s.hits,s.recall*s.events)
    equal(s.slots,(s.candidate_n*s.budget_pct+99)//100)
    equal(s.selected,s[[f"picked_{k}" for k in DATES]].sum(axis=1))
    equal(s.slot_months,sum((12-m)*s[f"picked_{m}"] for m in DATES))
    a=s.query("split=='store_fold' and budget_pct==10").groupby("schedule").sum(numeric_only=True)
    equal(a.hits.loc[["january","march","june","quarterly"]],[5704,6882,7780,8814])
    equal(a.hit_months.loc[["january","march","june","quarterly"]],[68448,72582,67968,64734])
    check(a.slots.eq(11537).all() and a.events.eq(13882).all(),"Alert totals")
    check(read("past_only").eval("last_used < year").all(),"Schedule selected too late")
    coverage=read("coverage").groupby(["split","year","schedule"])[["n","events","selected","hits"]].sum()
    row=s.query("budget_pct==10").set_index(["split","year","schedule"]).loc[coverage.index]
    equal(coverage,row[["candidate_n","events","selected","hits"]])
    f=read("flows")
    z=read("states").set_index(["cohort","year","state"])
    t=read("transitions").set_index(["cohort","origin","destination"])
    idx=["cohort","year","origin"]
    prev=f.groupby(idx)["count"].sum()
    nxt=f.assign(year=f.year+1).groupby(["cohort","year","destination"])["count"].sum()
    equal(prev,z.loc[prev.index,"count"])
    equal(nxt,z.loc[nxt.index,"count"])
    summed=f.groupby(["cohort","origin","destination"])["count"].sum()
    equal(summed,t.loc[summed.index,"count"])
    equal(t["count"],t.n*t.rate)
    equal(t.groupby(level=[0,1]).rate.sum(),np.ones(12))
    equal(t.loc[2015,"count"].sum(),122526)
    a=read("relapse").groupby("origin")[["n","next_gap"]].sum()
    equal(a.loc["return"],[1713,672])
    equal(a.loc["active"],[76959,5880])
    dur=read("duration").groupby(["cohort","year","state"])[["n","returns"]].sum()
    m=f.query("destination=='return'").set_index(idx).loc[dur.index]
    equal(dur,m[["n","count"]])
    tr=read("training_windows")
    check((tr.last_gap+2==tr.complete_by).all() and (tr.complete_by<=tr.gap).all(),"Censoring")
    stats=read("persistence")
    expected=tr.groupby(["task","split","gap"]).test_n.sum()
    for r in stats.itertuples():
        check(r.n==expected[r.task,r.split,r.gap],"Test size")
        equal(r.actual,r.events/r.n)
    for r in read("persistence_summary").itertuples():
        q=stats[(stats.task==r.task)&(stats.split==r.split)&(stats.model==r.model)]
        equal([q.n.sum(),q.events.sum()],[r.n,r.events])
        if r.model!="base_rate":
            equal(np.average(q.auc,weights=q.n),r.annual_auc)
        if r.model not in ("v3_return","last_date"):
            equal(np.average(q.brier,weights=q.n),r.brier)
    p=read("persistence_capacity")
    equal(p.hits,p.selected*p.precision)
    equal(p.hits,p.events*p.recall)
    j=p.query("task=='joint' and split=='store_fold' and share==0.2").groupby("model").hits.sum()
    equal(j.loc[["v3_return","durable"]],[673,674])
    batches=read("monthly_review").query("share==.2 and split=='store_fold'").groupby("model").sum(numeric_only=True)
    equal(batches.loc["first_month",["n","months","selected","hits"]],[2710,48,562,288])
    check(batches.loc["gap_features","hits"]==276,"Comparison")
    plan=read("allocation_plan")
    check(plan.status.eq("unverified").all() and plan.as_of.eq("2021-12-31").all(),"As-of date")
    equal(plan.total_slots,plan.first_batch+plan.march_reserved)
    print("Verified 31 aggregate tables, schedule totals, transition margins and training cutoffs.")


def verify_docs():
    from brief import pages,OUTPUTS
    root=activity.HERE
    images=[]
    for filename in OUTPUTS:
        path=root/"charts"/filename
        with Image.open(path) as img:
            check(img.size==(1480,740) and img.format=="PNG",filename)
            img.verify()
        images.append(path.read_bytes())
    for lang,md in [("zh","FINDINGS.md"),("en","FINDINGS_EN.md")]:
        text=(root/md).read_text(encoding="utf-8")
        path=root/f"report-{lang}.docx"
        doc=Document(path)
        chapters=pages(lang)
        check(len(chapters)==len(doc.tables)==len(doc.inline_shapes)==10,"Report structure")
        with ZipFile(path) as z:
            check(z.testzip() is None,"Damaged DOCX")
            check(not any(b'TargetMode="External"' in z.read(k)
                          for k in z.namelist() if k.endswith(".rels")),"External attachment")
        paras=[p.text for p in doc.paragraphs]
        for i,(section,tab,img) in enumerate(zip(chapters,doc.tables,doc.inline_shapes)):
            for v in (section.title,section.lead,section.method,section.decision):
                check(v in text and v in paras,"Narrative mismatch")
            rows=[section.columns]+section.rows
            check(rows==[[c.text for c in row.cells] for row in tab.rows],"Word table mismatch")
            for row in rows:
                check("| "+" | ".join(row)+" |" in text,"Markdown table mismatch")
            rel=img._inline.graphic.graphicData.pic.blipFill.blip.embed
            check(doc.part.related_parts[rel].blob==images[i],"Image mismatch")
            check(f"](charts/{OUTPUTS[i]})" in text,"Missing Markdown chart")
        for dest in re.findall(r"\]\(([^)]+)\)",text):
            check((root/dest).is_file() and (root/dest).resolve().is_relative_to(root.resolve()),dest)
    print("Verified 10 figures and the two 10-section reports in Markdown and Word.")


def private_file(name):
    return pd.read_csv(CACHE/(name+".csv.gz"),float_precision="round_trip")


def verify_private():
    ids,data=activity.load_activity()
    rv=data["r"][0]
    alerts=private_file("alerts")
    check(len(alerts)==230700 and not alerts.duplicated(["business_id","year","split"]).any(),"Alert keys")
    schedules=read("schedules").set_index(["split","year","budget_pct","schedule"])
    for (split,t),a in alerts.groupby(["split","year"]):
        ix=ids.get_indexer(a.business_id)
        begin=(t-activity.FIRST)*12
        check(ix.min()>=0,"Unknown listing")
        r=rv[ix,begin:begin+12]
        equal(a.observed,r.sum(axis=1)==0)
        for month in DATES:
            scores=a["p"+str(month)]
            equal(scores.notna(),r[:,:month].sum(axis=1)==0)
            check(scores.dropna().between(0,1).all(),"Risk range")
        y=a.observed.to_numpy()
        scores=a[["p0","p3","p6","p9"]].to_numpy()
        for pct in (5,10,20):
            for name,wt in SCHEDULES.items():
                plan=schedules.loc[split,t,pct,name]
                allocated=np.full(len(a),-1)
                last=0
                for j,m in enumerate(DATES):
                    target=int(plan.slots*sum(wt[:j+1])//sum(wt))
                    k=target-last
                    last=target
                    valid=(allocated<0)&np.isfinite(scores[:,j])
                    top=pd.Series(scores[:,j]).where(valid).dropna().nlargest(k,keep="first")
                    allocated[top.index]=m
                    check(len(top)==plan[f"picked_{m}"],"Incorrect batch size")
                if pct==10:
                    equal(allocated,a["batch_"+name])
                equal([(allocated>=0).sum(),y[allocated>=0].sum(),
                       ((12-allocated[allocated>=0])*y[allocated>=0]).sum()],
                      [plan.selected,plan.hits,plan.hit_months])
    replay=private_file("initial_2022")
    check(replay.status.eq("unverified").all() and replay.business_id.is_unique,"Replay flags")
    for row in read("allocation_plan").itertuples():
        equal(replay["first_"+str(row.budget_pct)].sum(),row.first_batch)
    print("Recomputed 192 schedules from 230,700 alert records and verified eligibility at each cutoff.")
    paths=private_file("trajectories")
    pos=ids.get_indexer(paths.business_id)
    check(len(pos)==20421 and pos.min()>=0 and paths.business_id.is_unique,"Cohort")
    annual={key:np.any(arr[0][pos,-96:].reshape(len(pos),8,12)>0,axis=2) for key,arr in data.items()}
    check(annual["r"][:,0].all(),"Cohort origin")
    for j,year in enumerate(range(2015,2022),start=1):
        code=np.full(len(pos),2)
        code[annual["c"][:,j]|annual["t"][:,j]]=1
        code[annual["r"][:,j]]=3
        code[annual["r"][:,j]&annual["r"][:,j-1]]=0
        equal(code,paths[str(year)])
    states=paths.iloc[:,1:].to_numpy()
    for r in read("flows").query("cohort==2015").itertuples():
        order=("active","other","quiet","return")
        j=r.year-2015
        equal(((states[:,j]==order.index(r.origin))&(states[:,j+1]==order.index(r.destination))).sum(),r.count)
    print("Rebuilt 122,526 annual state transitions from monthly counts.")
    h=private_file("persistence")
    check(not h.duplicated(["task","business_id","gap","split"]).any(),"Duplicate return")
    expected=read("persistence").set_index(["task","split","gap","model"])
    labels={}
    for (task,split,t),g in h.groupby(["task","split","gap"]):
        pos=ids.get_indexer(g.business_id)
        check(pos.min()>=0,"Return ID")
        a=(t+1-activity.FIRST)*12
        events=rv[pos,a:a+24]
        check(events.shape[1]==24 and not rv[pos,a-12:a].any(),"Incomplete or ineligible gap")
        targets=[]
        for row in events:
            times=np.flatnonzero(row)
            if len(times)==0 or times[0]>=12:
                targets.append((0,False,False))
            else:
                days=times-times[0]
                keep=days[(days>0)&(days<=12)]
                targets.append((int(times[0])+1,len(set((keep-1)//3))>=2,(keep>=7).any()))
        month,continuous,late=np.asarray(targets).T
        equal(g.observed,continuous)
        equal(g.late,late)
        if task=="after":
            check((month>0).all(),"Expected a return")
            equal(g.return_month,month)
        labels[task,split,t]=set(g.business_id[month>0])
        y=g.observed.to_numpy()
        for model in (["base_rate","durable","v3_return","last_date"] if task=="joint"
                      else ["base_rate","gap_features","first_month"]):
            pred=g[model].to_numpy()
            r=expected.loc[task,split,t,model]
            equal([r.n,r.events],[len(g),y.sum()])
            if model not in ("last_date","v3_return"):
                equal([pred.mean(),np.mean((pred-y)**2)],[r["mean"],r.brier])
            if model!="base_rate":
                _,bins=np.unique(pred,return_inverse=True)
                pos=np.bincount(bins,weights=y)
                neg=np.bincount(bins,weights=1-y)
                equal(np.dot(pos,np.cumsum(neg)-.5*neg)/(pos.sum()*neg.sum()),r.auc)
    for task,split,t in labels:
        check(labels["after",split,t]==labels["joint",split,t],"Return cohort mismatch")
    def batch_score(g,model,share):
        size=int(np.ceil(share*len(g)))
        cutoff=g[model].nlargest(size).iloc[-1]
        high=g[model].gt(cutoff)
        same=g[model].eq(cutoff)
        w=high.astype(float)+same*((size-high.sum())/same.sum())
        return np.array([size,np.dot(w,g.observed),np.dot(w,g.late)])
    for table in ["persistence_capacity","monthly_review"]:
        for r in read(table).itertuples():
            task=r.task if table=="persistence_capacity" else "after"
            g=h[(h.task==task)&(h.split==r.split)&(h.gap==r.gap)]
            batches=[g] if table=="persistence_capacity" else [q for _,q in g.groupby("return_month")]
            result=sum(batch_score(q,r.model,r.share) for q in batches)
            equal(result,[r.selected,r.hits,r.late_hits])
    print("Recomputed 24-month outcomes, model scores and annual and monthly shortlist precision.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published",action="store_true")
    args=parser.parse_args()
    if args.published:
        activity.HERE=Path(__file__).resolve().parents[2]/"v4"
        activity.TABLES=activity.HERE/"tables"
    verify_aggregates()
    if not args.published:
        verify_private()
    verify_docs()
