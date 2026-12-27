"""Sensitivity to lead time. Values are scenarios, with no inferred intervention effects."""
import numpy as np
from activity import read,report


def run():
    s=read("budget").query("method=='updated'").copy()
    # Taking all places in January is identical for all later dates.
    s=s[(s.jan_pct<100)|(s.month==3)].copy()
    output,rolling=[],[]
    for split,part in s.groupby("split"):
        for power in [0.,.5,1.,2.]:
            x=part.copy()
            x["weight"]=((12-x.month)/12)**power
            x["value"]=x.early_hits+x.later_hits*x.weight
            if power==1:
                np.testing.assert_allclose(x.value*12,x.hit_months)
            totals=x.groupby(["month","jan_pct"])[["slots","total_hits","early_hits","later_hits",
                                                    "slot_months","hit_months","value"]].sum()
            assert len(totals)==13 and totals.slots.eq(11537).all()
            for (month,pct),r in totals.iterrows():
                output.append(dict(split=split,power=power,update=month if pct<100 else 0,
                                  jan_pct=pct,slots=int(r.slots),hits=int(r.total_hits),
                                  mean_months=r.slot_months/r.slots,weighted_hits=r.value,
                                  rank=1+int((totals.value>r.value).sum())))
            # Select the schedule using earlier completed test years only.
            # The initial 2018 observation is used to choose the 2019 schedule.
            for year in [2019,2020,2021]:
                before=x[x.year<year]
                prev=before.groupby(["month","jan_pct"])[["value","slot_months"]].sum()
                best=prev.sort_values(["value","slot_months"],ascending=False).index[0]
                current=x[x.year==year].set_index(["month","jan_pct"])
                q=current.loc[best]
                rolling.append(dict(split=split,power=power,year=year,last_used=int(before.year.max()),
                                    update=int(best[0]) if best[1]<100 else 0,jan_pct=int(best[1]),
                                    slots=int(q.slots),hits=int(q.total_hits),weighted_hits=q.value,
                                    jan_hits=int(current.loc[(3,100),"total_hits"]),
                                    march_half=current.loc[(3,50),"value"],june_half=current.loc[(6,50),"value"]))
    report("timing_values",output)
    report("past_only",rolling)


if __name__=="__main__":
    run()
