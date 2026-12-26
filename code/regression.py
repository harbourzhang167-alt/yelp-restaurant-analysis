"""Train-only preprocessing, ridge logistic regression and rank-based AUC."""
import numpy as np
import pandas as pd

def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-30,30)))


def fit_apply(train, target, test, return_coef=False):
    """Ridge logit, training-only imputation and scaling, unpenalized intercept."""
    avg = np.nanmean(train, axis=0)
    def center(x):
        return np.where(np.isnan(x), avg, x) - avg
    raw = center(train)
    sd = raw.std(axis=0, ddof=1)
    sd[sd == 0] = 1
    x = np.column_stack((np.ones(len(train)), raw/sd))
    b = np.zeros(x.shape[1])
    penalty = np.eye(len(b))
    penalty[0, 0] = 0
    for _ in range(40):
        p = sigmoid(x @ b)
        w = np.maximum(p*(1-p),1e-8)
        delta = np.linalg.solve(x.T @ (w[:,None]*x)+penalty, x.T @ (target-p)-penalty @ b)
        b += delta
        if np.max(np.abs(delta)) < 1e-7:
            break
    else:
        raise RuntimeError("IRLS did not converge")
    pred = sigmoid(b[0]+center(test)/sd @ b[1:])
    return (pred,b[1:]) if return_coef else pred


def metric(y, pred):
    assert np.isfinite(pred).all()
    n1 = y.sum()
    n0 = len(y) - n1
    ranks = pd.Series(pred).rank().to_numpy()
    auc = (ranks[y==1].sum() - n1*(n1+1)/2) / (n1*n0)
    k = int(np.ceil(len(y)*0.1))
    high = np.argsort(-pred)[:k]
    return dict(n=len(y), events=int(n1), actual=y.mean(), predicted=pred.mean(),
                AUC=auc, Brier=np.mean((y-pred)**2), top10pct_rate=y[high].mean())
