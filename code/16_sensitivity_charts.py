"""Joint sensitivity and differences due to unequal exposure durations."""
from plate import Plate, read, info, ink, muted, teal, np

d=read("07_sensitivity_kstar")
f=info("07_profit")["fixed"]
surface=d[d.fixed==f].pivot(index="margin",columns="c",values="kstar")
p=Plate(28,"不同毛利率与打卡换算率下的临界租金比","Rent ratio at equal modeled returns across margins and visits per check-in",
        f"Monthly fixed costs outside rent     /     USD {f:,.0f}     •     Darker cells allow a higher rent ratio.")
for i,(m,row) in enumerate(surface.iterrows()):
    p.text(65,320+63*i,f"{m:.0%}",20,ink,True)
    for j,(c,k) in enumerate(row.items()):
        x,y=210+j*114,320+63*i
        if i==0:
            p.text(x,252,f"{c:,}",18,ink,True,"mm")
        col=np.clip((k-1)/9,0,1)
        rgb=tuple(int(a*(1-col)+b*col) for a,b in zip((233,245,246),(0,89,99)))
        p.d.rectangle((x-55,y-30,x+55,y+30),rgb)
        p.text(x,y,f"{k:.2f}×",19,"white" if col>.62 else ink,True,"mm")
p.finish("sensitivity_surface")
d=read("07_sensitivity_grid")
g=d[(d.c==2000)&(d.margin==.70)&(d.k==3)]
p=Plate(29,"固定成本对两档模拟利润差的影响","D10 minus D1 modeled return in USD thousands",
        "Monthly fixed costs outside rent     •     2,000 visits per check-in     •     Margin 70%     •     Rent ratio 3×")
p.bars([f"USD {x:,.0f}" for x in g.fixed],g.gap/1000,"{:+,.1f}k",color=teal)
p.finish("fixed_cost_irrelevance")
