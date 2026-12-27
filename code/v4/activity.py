"""V4. Local monthly counts and last dates from three streams."""
from pathlib import Path
import hashlib
import sys
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
HERE = BASE.parent/"analysis"/"out_v4"
V3 = HERE.parent/"out_v3"
CACHE = HERE/"private"
TABLES = HERE/"tables"
sys.path[1:1] = [str(BASE/"v3"),str(BASE)]
import v2

FIRST, LAST = 2005, 2021
MONTHS = (LAST-FIRST+1)*12
STREAMS = dict(r=("final_performance_master","review_date"),
               c=("cleaned_checkin_expanded","checkin_timestamp"),
               t=("yelp_tips","date"))


def report(name, df):
    data = pd.DataFrame(df)
    assert not set(data) & {"business_id","user_id","name","address","review_id","text"}
    TABLES.mkdir(parents=True,exist_ok=True)
    data.to_csv(TABLES/(name+".csv"),index=False,encoding="utf-8-sig",
                float_format="%.12g",lineterminator="\n")
    return data


def read(name):
    return pd.read_csv(TABLES/(name+".csv"))


def stores():
    ids = pd.Index(v2.read_source("cleaned_restaurants",["business_id"]).business_id)
    assert len(ids)==52286 and ids.is_unique
    return ids


def signature(ids):
    return hashlib.sha256(("\n".join(ids)).encode()).hexdigest()


def build_activity():
    CACHE.mkdir(parents=True,exist_ok=True)
    ids = stores()
    audit = pd.read_csv(V3/"tables/inputs.csv").set_index("stream")
    records = []
    for key,(table,col) in STREAMS.items():
        size = len(ids)*MONTHS
        counts = np.zeros(size, dtype=np.int32)
        last = np.full(size,-1,dtype=np.int32)
        total = 0
        for z in pd.read_csv(v2.D/f"bdao_group4.{table}.csv",usecols=["business_id",col],chunksize=400000):
            total += len(z)
            dt = (pd.to_datetime(z[col].astype("int64"),unit="s") if key=="c" else
                  pd.to_datetime(z[col],format="ISO8601"))
            assert dt.notna().all()
            month = ((dt.dt.year-FIRST)*12+dt.dt.month-1).to_numpy(dtype=np.int32)
            ix = ids.get_indexer(z.business_id)
            assert ix.min()>=0 and month.min()>=0
            keep = month<MONTHS
            flat = ix[keep]*MONTHS+month[keep]
            day = dt.to_numpy("datetime64[D]").astype("int32")[keep]
            np.add.at(counts,flat,1)
            np.maximum.at(last,flat,day)
        assert total == audit.at[key,"records"] and counts.sum() == audit.at[key,"usable"]
        counts = counts.reshape(len(ids),MONTHS)
        last = last.reshape(len(ids),MONTHS)
        assert (counts>0).sum() == (last>=0).sum()
        assert counts.max() < 65535 and last.max()<32767
        if key=="r":
            q = v2.read_source("restaurant_quarterly_trajectory",
                               ["business_id","review_quarter","quarterly_review_count"])
            when = pd.to_datetime(q.review_quarter)
            index = ((when.dt.year-FIRST)*4+when.dt.quarter-1).to_numpy()
            seen = index < MONTHS//3
            pos = ids.get_indexer(q.business_id)
            assert pos.min() >= 0 and not q.duplicated(["business_id","review_quarter"]).any()
            quarterly = counts.reshape(len(ids),-1,3).sum(axis=2)
            assert np.count_nonzero(quarterly)==seen.sum()==975546
            np.testing.assert_array_equal(quarterly[pos[seen],index[seen]],
                                          q.loc[seen,"quarterly_review_count"].to_numpy())
            print("Verified",seen.sum(),"store quarters.")
        np.savez_compressed(CACHE/(key+".npz"),n=counts.astype("uint16"),last=last.astype("int16"),
                            order=signature(ids))
        records.append(dict(stream=key,total=total,through_2021=int(counts.sum()),
                            dropped_2022=total-int(counts.sum()),active_months=int((counts>0).sum())))
        print(key,records[-1],flush=True)
    report("source_audit",records)


def load_activity():
    ids = stores()
    data = {}
    for key in STREAMS:
        with np.load(CACHE/(key+".npz"),allow_pickle=False) as z:
            assert str(z["order"])==signature(ids)
            data[key] = (z["n"],z["last"])
    return ids,data


def panel():
    p = pd.read_csv(V3/"private/panel.csv.gz",float_precision="round_trip")
    assert len(p)==269836 and not p.duplicated(["business_id","target_year"]).any()
    assert p.groupby("business_id").store_fold.nunique().max()==1
    assert p.groupby("location").city_fold.nunique().max()==1
    return p


def window(array,ix,start,k):
    return array[ix[:,None],start[:,None]+np.arange(k)]


if __name__ == "__main__":
    build_activity()
