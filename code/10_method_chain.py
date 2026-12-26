"""Four distinct populations, outcomes and validation designs."""
from plate import Plate,read,info,ink,teal,rust,blue,muted,rule

p=Plate(20,"四个问题，四种分析口径","One restaurant sample, four different questions",
        "Source     /     Local Yelp academic export     •     Each panel has its own population and measurement window.")
scope=info("03_scope")
fit=info("07_traffic_fit")
profit=info("07_profit")
risk=info("08_scope")
rows=[
    ("营业状态   /   Snapshot", f"{scope['stores']:,}   listings","City holdouts","Can a model distinguish open from closed listings in other cities?"),
    ("打卡强度   /   Check-ins", f"{fit['n']:,}   with check-ins","Log-rate regression","How does monthly check-in activity vary with nearby restaurant density?"),
    ("盈利情景   /   Scenarios", f"{profit['n']:,}   closed, price known","Joint sensitivity","When do the two density groups earn equal modeled returns?"),
    ("评论中断   /   Review gaps", f"{risk['stores']:,}   eligible stores","Calendar backtests","Does a change in ratings help identify stores with no reviews next year?")]
for i,(title,n,method,description) in enumerate(rows):
    y=272+i*148
    p.text(65,y,f"0{i+1}",34,teal,True)
    p.text(166,y,title,26,ink,True)
    p.text(645,y,n,22,blue,True)
    p.text(1410,y,method,21,rust,True,"rm")
    p.text(166,y+51,description,22,muted)
    if i<3:
        p.d.line((68,y+95,1415,y+95),rule,2)
p.finish("method_chain")
