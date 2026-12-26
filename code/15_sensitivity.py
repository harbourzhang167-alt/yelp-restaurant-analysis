"""Joint sensitivity over visits per check-in, margin, fixed costs and rent."""
from itertools import product
import numpy as np
import pandas as pd
from v2 import read, save
from economics import threshold, profits

tab = read("07_profit_by_density")
customers = [200,350,500,750,1000,1500,2000,3000,5000,8000,12000]
margins = [.50,.55,.60,.65,.70,.75,.80,.85]
fixed_costs = [6000,9000,12000,16000,20000,25000]
rents = [1.5,2,2.5,3,4,6]
crossings, grid = [], []
for c,m,f in product(customers,margins,fixed_costs):
    star = threshold(tab,c,m,f)
    at_star = profits(tab,c,m,f,star)
    assert abs(at_star[-1]-at_star[0])<1e-5
    crossings.append(dict(c=c,margin=m,fixed=f,kstar=star))
    for k in rents:
        pi = profits(tab,c,m,f,k)
        gap = pi[-1]-pi[0]
        assert (gap>0)==(k<star)
        grid.append(dict(c=c,margin=m,fixed=f,k=k,d1=pi[0],d10=pi[-1],gap=gap,dense_wins=gap>0))
grid = pd.DataFrame(grid)
save("07_sensitivity_grid",grid)
save("07_sensitivity_kstar",pd.DataFrame(crossings))
rates = grid.groupby("k").agg(share=("dense_wins","mean"),median_gap=("gap","median"))
save("07_sensitivity_shares",rates.reset_index())
print(rates.to_string())
