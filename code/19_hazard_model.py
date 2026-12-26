"""Pooled logit on active risk periods. Store-clustered sandwich intervals."""
import numpy as np
import pandas as pd
from regression import fit_apply
from v2 import PRIVATE, save

pp = pd.read_csv(PRIVATE/"08_gap_risk.csv.gz")
features = ["log_volume","volume_change","rating","rating_change","no_prior","log_age"]
year = pd.get_dummies(pp.year, drop_first=True, dtype=float)
x = np.column_stack([pp[features].to_numpy(),year.to_numpy()])
y = pp.gap.to_numpy()
p,b = fit_apply(x,y,x,return_coef=True)
x -= x.mean(axis=0)
x /= x.std(axis=0,ddof=1)
a = np.column_stack([np.ones(len(x)),x])
penalty = np.eye(a.shape[1])
penalty[0,0]=0
bread = np.linalg.inv(a.T @ (a*(p*(1-p))[:,None])+penalty)
start = np.r_[0, np.flatnonzero(np.diff(pp.store))+1]
u = np.add.reduceat(a*(y-p)[:,None],start,axis=0)
se = np.sqrt(np.diag(bread @ (u.T@u) @ bread))[1:]
table = pd.DataFrame([dict(feature=key, odds_ratio=np.exp(b[i]),lo=np.exp(b[i]-1.96*se[i]),
                        hi=np.exp(b[i]+1.96*se[i])) for i,key in enumerate(features)])
save("08_gap_odds",table)
save("08_gap_by_year", pp.groupby("year").gap.agg(["size","sum","mean"]).reset_index())
print(table.to_string(index=False))
