"""Shared input, output and scope definitions. The V1 output tree stays read-only."""
import os
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "out_v2"
PRIVATE = OUT / "private"
CHARTS = OUT / "charts"
D = ROOT / "data" / "bigquery"
ATTR = ["is_delivery", "is_takeout", "is_has_tv", "is_reservations",
        "is_outdoor_seating", "is_caters", "is_good_for_kids",
        "is_accepts_credit_cards", "is_bike_parking"]


def read_source(name, columns):
    return pd.read_csv(D / f"bdao_group4.{name}.csv", usecols=columns, low_memory=False)


def read(name):
    return pd.read_csv(OUT / (name + ".csv"), low_memory=False)


def save(name, frame, private=False):
    target = (PRIVATE if private else OUT) / (name + ".csv")
    if "business_id" in frame.columns and not private:
        raise ValueError("Per-store data is private")
    target.parent.mkdir(exist_ok=True, parents=True)
    frame.to_csv(target, encoding="utf-8-sig", index=False)


def summary(name, **data):
    (OUT / (name + ".json")).write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False,
                   default=lambda x: x.item())+"\n", encoding="utf-8")


def features():
    f = pd.read_csv(PRIVATE / "business_features.csv", low_memory=False)
    if not f.business_id.is_unique or f.business_id.isna().any():
        raise ValueError("Expected unique stores")
    return f


def city_key(f):
    label = (f.city.str.lower().str.strip().str.replace(r"[.,]", " ", regex=True)
             .str.replace("saint ", "st ", regex=False).str.replace("ft ", "fort ", regex=False)
             .str.replace(r"\s+", "", regex=True))
    return f.state + "|" + label


def groups(values, k=10):
    return pd.qcut(values, k, labels=False, duplicates="drop")+1


def contrast(frame, column, rng, n=20000):
    """Resample the two observed binary proportions. Keep missing values separate."""
    y = 1 - frame.is_open
    a, b = y[frame[column].eq(1)], y[frame[column].eq(0)]
    missing = y[frame[column].isna()]
    if not len(a) or not len(b) or len(a)+len(b)+len(missing) != len(y):
        raise ValueError("Invalid binary groups for " + column)
    sizes = np.array([len(a), len(b)])
    samples = rng.binomial(sizes, [a.mean(), b.mean()], size=(n,2)) / sizes
    lo, hi = np.percentile(samples[:,0]-samples[:,1], [2.5,97.5])
    return dict(attribute=column[3:], n_true=len(a), n_false=len(b), n_unknown=len(missing),
                closure_true=a.mean(), closure_false=b.mean(), closure_unknown=missing.mean(),
                diff=a.mean()-b.mean(), lo=lo, hi=hi)
