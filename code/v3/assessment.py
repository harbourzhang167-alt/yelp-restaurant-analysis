"""Combine annual calibration errors without letting high and low years cancel."""
import numpy as np
import pandas as pd
from panel import PRIVATE,read,write
from backtest import PRIMARY


def compare():
    raw=pd.read_csv(PRIVATE/"holdouts.csv.gz")
    stats=read("backtests")
    rows=[]
    for (target,split),f in raw.groupby(["target","split"]):
        for method in ("raw","recent2","calibrated"):
            mname=PRIMARY[target] if method=="raw" else method
            s=stats[(stats.target==target)&(stats.split==split)&(stats.model==mname)]
            assert s.n.sum()==len(f)
            y=f.observed.to_numpy()
            base=(f.raw.to_numpy()-y)**2
            loss=(f[method].to_numpy()-y)**2
            brier=np.average(s.Brier,weights=s.n)
            np.testing.assert_allclose(loss.mean(),brier,atol=1e-10)
            # Empirical paired difference in held-out Brier loss. Sum within
            # store first, accounting for repeated person-years in the gap task.
            delta=loss-base
            centered=pd.Series(delta-delta.mean(),index=f.business_id).groupby(level=0).sum()
            n=len(centered)
            se=np.sqrt(n/(n-1)*np.dot(centered,centered))/len(f)
            rows.append(dict(target=target,split=split,method=method,n=len(f),stores=n,
                Brier=brier,log_loss=np.average(s.log_loss,weights=s.n),
                annual_ECE=np.average(s.ECE,weights=s.n),
                mean_abs_year_bias=np.average(s.bias.abs(),weights=s.n),
                delta=delta.mean(),low=delta.mean()-1.96*se,high=delta.mean()+1.96*se,
                improved_years=int((s.Brier.to_numpy()<stats.loc[(stats.target==target)&
                    (stats.split==split)&(stats.model==PRIMARY[target]),"Brier"].to_numpy()-1e-10).sum())))
    frame=pd.DataFrame(rows)
    write("calibration_summary",frame)
    print(frame.round(5).to_string(index=False))


if __name__=="__main__":
    compare()
