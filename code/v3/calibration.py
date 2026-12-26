"""Temporal, group-disjoint calibration. Inputs are past complete outcomes only."""
from itertools import combinations
import numpy as np
from panel import fit_apply
from regression import sigmoid

FOLDS=range(5)


def log_odds(p):
    x=np.clip(np.asarray(p,float),1e-8,1-1e-8)
    return np.log(x)-np.log1p(-x)


def apply_map(p,a,b):
    return sigmoid(a+b*log_odds(p))


def learn_map(pred,y):
    """Fit a logistic intercept and slope on earlier out-of-sample predictions."""
    z=log_odds(pred)
    x=np.column_stack([np.ones(len(z)),z])
    y=np.asarray(y,float)
    if not (len(y)==len(z) and np.isfinite(z+y).all() and 0<y.mean()<1):
        raise ValueError("Invalid calibration data")
    coef=np.array([0.,1.])
    for _ in range(50):
        fitted=sigmoid(x@coef)
        hess=x.T@((fitted*(1-fitted))[:,None]*x)
        step=np.linalg.solve(hess,x.T@(y-fitted))
        coef+=step
        if np.abs(step).max()<1e-9:
            if not np.isfinite(coef).all() or coef[1]<=0:
                raise ValueError("Non-increasing mapping")
            return tuple(coef)
    raise ArithmeticError("Calibration did not converge")


def train_mask(year,fold,test_year,start,excluded):
    ids=(year>=start)&(year<test_year)&~np.isin(fold,excluded)
    if not ids.any() or year[ids].max()>=test_year or np.isin(fold[ids],excluded).any():
        raise ValueError("Invalid historical split")
    return ids


def held_out(x,y,year,fold,test_year,start):
    test=year==test_year
    out=np.full(len(y),np.nan)
    for f in FOLDS:
        train=train_mask(year,fold,test_year,start,[f])
        valid=test&(fold==f)
        out[valid]=fit_apply(x[train],y[train],x[valid])
    if not np.isfinite(out[test]).all():
        raise ValueError("Incomplete test folds")
    return out[test]


def calibration_pool(x,y,year,fold,cal_year,start):
    """Outer test fold f stays unseen even in historical calibration scores.

    Use the other four folds as inner holdouts, one at a time. A model that
    omits folds f and g can serve both outer/inner assignments in one fit.
    """
    mask=year==cal_year
    dest=np.full((5,int(mask.sum())),np.nan)
    group=fold[mask]
    for f,g in combinations(FOLDS,2):
        train=train_mask(year,fold,cal_year,start,[f,g])
        use=(group==f)|(group==g)
        pred=fit_apply(x[train],y[train],x[mask][use])
        dest[f,group==g]=pred[group[use]==g]
        dest[g,group==f]=pred[group[use]==f]
    assert np.array_equal(np.isfinite(dest),np.arange(5)[:,None]!=group)
    return [(dest[f,group!=f],y[mask][group!=f]) for f in FOLDS]


def recalibrate(pool,raw,test_fold,yr):
    out=np.full(len(raw),np.nan)
    audit=[]
    for f in FOLDS:
        old=[pool[k][f] for k in (yr-2,yr-1)]
        p=np.concatenate([v[0] for v in old])
        y=np.concatenate([v[1] for v in old])
        a,b=learn_map(p,y)
        sel=test_fold==f
        out[sel]=apply_map(raw[sel],a,b)
        audit.append(dict(outcome=yr,fold=f,first=yr-2,last=yr-1,n=len(p),events=int(y.sum()),
                          raw_mean=p.mean(),actual=y.mean(),intercept=a,slope=b,test_n=int(sel.sum())))
    if not np.isfinite(out).all():
        raise ValueError("Incomplete calibrated predictions")
    return out,audit


def reliability(y,p):
    """Fixed probability bins, including exactly 1.0 in the final bin."""
    bins=np.minimum((p*10).astype(int),9)
    result=[]
    for k in np.unique(bins):
        ids=bins==k
        result.append(dict(bin=int(k),n=int(ids.sum()),predicted=p[ids].mean(),
                           actual=y[ids].mean(),events=int(y[ids].sum())))
    return result
