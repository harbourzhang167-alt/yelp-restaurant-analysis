"""Use the same density groups and break-even function as the sensitivity table."""
from plate import Plate, read, info, teal, rust

data=info("07_profit")
d=read("07_profit_breakeven")
p=Plate(26,"两档情景利润相等时的租金比","D10 to D1 rent ratio at equal modeled profit",
        f"Assumed visits per check-in on the left     •     Calibrated point {data['c']:,.0f}     •     Rent threshold {data['k']:.2f}×")
p.bars([f"{x:,.0f} visits" for x in d.customers],d.k,"{:.2f}×")
p.finish("profit_breakeven")

d=read("07_profit_by_density")
p=Plate(27,"同一密度边界下的利润情景与关闭占比","Illustrative profit and observed closure shares use the same density cutpoints",
        f"Upper panel uses {data['n']:,} closed stores with known prices. Lower panel includes every store with check-ins.")
labels=[f"D{x}" for x in d.band]
p.series(labels,d.net_usd/1000,"累计利润情景（千美元）     /     Modeled net return in USD thousands","{:+,.0f}",teal,237,435,False)
p.series(labels,d.closure_rate,"快照关闭比例     /     Closed at snapshot","{:.1%}",rust,518,742)
p.finish("survival_vs_profit")
