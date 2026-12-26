"""Apply the check-in sample's density cutpoints to the closed, known-price subset."""
import numpy as np
import pandas as pd
from economics import calibration, threshold, profits, rents, DEFAULT_K, FIXED, MARGIN, SPARSE_RENT, TICKET
from v2 import read, save, summary

tr = read("private/07_traffic_features")
bounds = read("07_traffic_density").set_index("decile")
assert tr.n_within_1_0km.between(tr.band.map(bounds.low),tr.band.map(bounds.high)).all()
closed = tr[tr.is_open.eq(0) & tr.price_num.notna()]
tab = closed.groupby("band").agg(n=("is_open","size"), V=("ck_events","median"),
              M=("ck_months","median"), t=("price_num","mean"))
assert list(tab.index) == list(range(1,11))
tab = tab.join(bounds[["low","high","closure_rate"]])
c = calibration(tab)
k = threshold(tab, c)
net = profits(tab, c)
tab["net_usd"] = net
tab["monthly_rent"] = rents(DEFAULT_K)
tab["rate"] = tab.V / tab.M
save("07_profit_by_density", tab.reset_index())
summary("07_profit", n=len(closed), c=c, k=k, rent_ratio=DEFAULT_K,
        fixed=FIXED, margin=MARGIN, sparse_rent=SPARSE_RENT, ticket=TICKET)
rows = []
for guess in sorted([200,500,1000,1500,2000,c,3000,5000,10000]):
    cross = threshold(tab, guess)
    pi = profits(tab, guess, k=cross)
    assert abs(pi[-1]-pi[0])<1e-5
    rows.append({"customers":guess,"k":cross})
save("07_profit_breakeven",pd.DataFrame(rows))
print("Calibration",c,"break-even multiple",k,"net",net[[0,-1]])
