"""Bilingual V4 figures. All data come from the aggregate CSV files."""
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw
from activity import HERE,read
from chartkit import font

OUT=HERE
CHARTS=OUT/"charts"
OUTPUTS=["01_timing.png","02_signals.png","03_capacity.png","04_tradeoff.png","05_bias.png",
         "06_states.png","07_relapse.png","08_persistence.png","09_monthly.png","10_plan.png"]
NAVY,MUTED,TEAL,BLUE,RED="#112F47","#4B6276","#00746C","#275D9A","#B14C32"
PALE,ICE,LINE="#EDF3F7","#DCF1EB","#D4E1E7"
F=lru_cache(maxsize=60)(font)


class Figure:
    def __init__(self,i,zh,en,note):
        self.i=i
        self.im=Image.new("RGB",(1480,740),"white")
        self.d=ImageDraw.Draw(self.im)
        self.box(0,0,1479,9,TEAL)
        self.t(56,48,"YELP    /    RESTAURANT ACTIVITY",21,TEAL,True)
        self.t(1424,48,f"V4       /       {i:02d}",22,TEAL,True,"rm")
        self.t(54,103,zh,36,NAVY,True)
        self.t(55,155,en,26,MUTED)
        self.line(55,194,1425,194)
        self.line(55,663,1425,663)
        self.t(55,700,note,21,MUTED)

    def t(self,x,y,s,size=25,c=NAVY,b=False,anchor="lm"):
        f=F(size,b)
        coords=(round(x),round(y))
        rect=self.d.textbbox(coords,str(s),font=f,anchor=anchor)
        if min(rect[:2])<0 or rect[2]>=1480 or rect[3]>=740:
            raise ValueError((self.i,s,rect))
        self.d.text(coords,str(s),font=f,fill=c,anchor=anchor)

    def box(self,x,y,u,v,c):
        self.d.rectangle((round(x),round(y),round(u),round(v)),fill=c)

    def line(self,x,y,u,v,c=LINE,w=2):
        self.d.line((x,y,u,v),fill=c,width=w)

    def point(self,x,y,c,r=10):
        self.d.ellipse((x-r,y-r,x+r,y+r),fill=c)

    def save(self):
        CHARTS.mkdir(parents=True,exist_ok=True)
        self.im.save(CHARTS/OUTPUTS[self.i-1])


def schedule():
    s=read("schedules").query("split=='store_fold' and budget_pct==10")
    values=s.groupby("schedule")[["hits","slots","slot_months"]].sum()
    fig=Figure(1,"同样的 11,537 个名额，推迟复核会缩短跟进时间",
        "Confirmed gaps and average months left in the year, by review schedule",
        "2018–2021     /     Each year has a 10% quota. Two batches split it equally, with the extra place in the later batch.")
    fig.t(58,238,"安排  /  Schedule",23,MUTED,True)
    fig.t(475,238,"命中断评  /  Gaps found",23,MUTED,True)
    fig.t(1420,238,"剩余月数  /  Months left",23,MUTED,True,"rm")
    for j,(k,label) in enumerate([("january","年初一次   /   January"),("march","年初与 3 月末   /   Jan + Mar"),
              ("june","年初与 6 月末   /   Jan + Jun"),("quarterly","每季分配   /   Quarterly"),
              ("september_only","9 月末一次   /   September")]):
        a=values.loc[k]
        y=301+j*76
        c=TEAL if k=="march" else BLUE
        fig.t(58,y,label,25,NAVY,True)
        fig.box(475,y-15,1045,y+15,PALE)
        fig.box(475,y-15,475+570*a.hits/11000,y+15,c)
        fig.t(1155,y,f"{a.hits:,}",26,c,True,"rm")
        fig.t(1405,y,f"{a.slot_months/a.slots:.1f}",27,c,True,"rm")
    fig.save()


def signals():
    q=read("june_ranking").query("split=='store_fold' and period=='2018-21'").groupby("method").hits.sum()
    fig=Figure(2,"年中筛掉已获评论的门店，贡献了大部分新增命中",
        "Incremental hits after reserving half the annual places for a June update",
        "Store holdouts     /     Each gain is measured against the preceding row. Earlier batches are never refunded.")
    fig.t(58,237,"逐步加入信息  /  Information available",23,MUTED,True)
    fig.t(1055,237,"命中  /  Hits",23,MUTED,True,"rm")
    fig.t(1420,237,"增量  /  Change",23,MUTED,True,"rm")
    for i,(k,lab) in enumerate([("jan","年初选完   /   January only"),("filter","年中筛选   /   Reuse January ranks"),
              ("conditional","重训   /   Refit on review-free cases"),("check_only","加打卡   /   Add check-ins"),
              ("updated","加短评   /   Add tips")]):
        y=302+i*76
        c=BLUE if i<3 else TEAL
        fig.t(58,y,lab,25,NAVY,True)
        fig.box(595,y-14,943,y+14,PALE)
        fig.box(595,y-14,595+348*q[k]/8000,y+14,c)
        fig.t(1070,y,f"{q[k]:,}",26,c,True,"rm")
        fig.t(1412,y,f"+{q[k]-previous:,}" if i else "—",27,c,True,"rm")
        previous=q[k]
    fig.save()


def capacity():
    b=read("schedules").query("split=='store_fold' and schedule=='quarterly'")
    g=b.groupby("budget_pct")[["hits","errors","unused","slots"]].sum()
    fig=Figure(3,"名额增至两成后，部分季度已没有足够的候选门店",
        "How a quarterly shortlist uses the annual budget at three capacity levels",
        "Green = confirmed gaps. Blue = later reviewed. Grey = unfilled. The denominator is the annual quota.")
    for x,k,c in [(60,"断评  /  Gaps",TEAL),(460,"误报  /  False alarms",BLUE),(995,"未使用  /  Unfilled","#AFC2CF")]:
        fig.box(x,235,x+28,258,c)
        fig.t(x+45,246,k,24,NAVY,True)
    for j,pct in enumerate((5,10,20)):
        row=g.loc[pct]
        y=322+117*j
        fig.t(56,y+18,f"{pct}%",32,NAVY,True)
        x=205.
        for key,col in [("hits",TEAL),("errors",BLUE),("unused","#AFC2CF")]:
            n=row[key]
            if not n: continue
            end=x+1200*n/row.slots
            fig.box(x,y-10,end,y+48,col)
            fig.t((x+end)/2,y+18,f"{n:,}",23,NAVY if key=="unused" else "white",True,"mm")
            x=end
    fig.save()


def tradeoff():
    s=read("timing_values").query("split=='store_fold' and rank==1").sort_values("power")
    fig=Figure(4,"越看重跟进时间，越应把名额留给较早的批次",
        "Share used in each batch under four hypothetical values of early follow-up",
        "13 schedules with up to two batches. A hit is weighted by (months left / 12) raised to the stated power.")
    for i,(x,lab,c) in enumerate([(60,"年初  /  Jan",BLUE),(377,"3 月末  /  Mar",TEAL),(717,"6 月末  /  Jun","#84507D"),(1070,"9 月末  /  Sep","#9B592C")]):
        fig.box(x,231,x+27,257,c)
        fig.t(x+43,244,lab,25,NAVY,True)
    for i,row in enumerate(s.itertuples()):
        y=321+87*i
        txt=["只看命中  /  Hits only","缓慢下降  /  Mild","线性下降  /  Linear","快速下降  /  Steep"][i]
        fig.t(58,y,txt,25,NAVY,True)
        fig.t(475,y,f"p = {row.power:g}",24,MUTED,False,"rm")
        x=531.
        for weight,c in [(row.jan_pct,BLUE),(100-row.jan_pct,{0:BLUE,3:TEAL,6:"#84507D",9:"#9B592C"}[row.update])]:
            if not weight:continue
            end=x+8.83*weight
            fig.box(x,y-25,end,y+25,c)
            fig.t((x+end)/2,y,f"{weight}%",24,"white",True,"mm")
            x=end
    fig.save()


def bias():
    b=read("june_calibration").query("split=='store_fold' and method=='updated' and year>=2018")
    fig=Figure(5,"年中更新缩小了 2020 年和 2021 年的全年断评率偏差",
        "Annual gap rate forecast error in percentage points, before and after the June update",
        "Predicted minus observed. By June, stores that already received a review have zero risk of a full-year gap.")
    for x,lab,c in [(270,"年初  /  January",BLUE),(868,"年中  /  June",TEAL)]:
        fig.point(x,235,c)
        fig.t(x+22,235,lab,24,c,True)
    axis=lambda v:820+v*86
    for v in (-6,-3,0,3,6):
        x=axis(v)
        fig.line(x,278,x,585,LINE if v else MUTED)
        fig.t(x,618,f"{v:+d}" if v else "0",21,MUTED,False,"mm")
    for j,r in enumerate(b.itertuples()):
        y=307+82*j
        fig.t(62,y,str(r.year),27,NAVY,True)
        a=(r.jan_rate-r.observed)*100
        z=r.annual_bias*100
        fig.line(axis(a),y-15,axis(z),y+15,LINE,4)
        for v,h,c in [(a,-15,BLUE),(z,15,TEAL)]:
            fig.point(axis(v),y+h,c)
            fig.t(axis(v)+(20 if v>=0 else -20),y+h,f"{v:+.2f}",23,c,True,"lm" if v>=0 else "rm")
    fig.save()


def states():
    z=read("transitions").query("cohort==2015").set_index(["origin","destination"])
    fig=Figure(6,"同一批门店从今年到明年的评论状态",
        "Annual transitions for 20,421 restaurants followed from 2015 through 2021",
        "Rows sum to 100% before rounding. A dash marks a transition ruled out by the state definitions.")
    names=["active","other","quiet","return"]
    labels=["连续  /  Active","其他  /  Other","静默  /  Quiet","复评  /  Return"]
    fig.t(56,237,"当年 → 次年  /  Next year",22,MUTED,True)
    for j,lab in enumerate(labels):
        fig.t(471+j*271,237,lab,23,NAVY,True,"mm")
    for i,src in enumerate(names):
        y=308+88*i
        fig.t(56,y,labels[i],25,NAVY,True)
        for j,dst in enumerate(names):
            x=471+j*271
            r=z.loc[(src,dst)]
            impossible=(src in ("active","return") and dst=="return") or (src in ("other","quiet") and dst=="active")
            bg=PALE if impossible else TEAL if r.rate>=.5 else "#A7DAD1" if r.rate>=.2 else ICE
            fig.box(x-132,y-40,x+132,y+40,bg)
            fig.t(x,y,"—" if impossible else f"{r.rate:.1%}",28,"white" if bg==TEAL else NAVY,True,"mm")
    fig.save()


def relapse():
    d=read("relapse").pivot(index="year",columns="origin",values=["n","next_gap"])
    rates=d.next_gap/d.n
    fig=Figure(7,"刚恢复评论的门店，下一年更容易再次断评",
        "Share with no reviews the following year, by current activity state",
        "Same 2015 cohort. The horizontal axis gives the current year. The final outcome year is 2021.")
    for x,lab,c in [(243,"连续有评  /  Active",BLUE),(819,"刚复评  /  Returned",RED)]:
        fig.point(x,236,c)
        fig.t(x+22,236,lab,24,c,True)
    Y=lambda a:572-475*a
    for frac in (0,.2,.4,.6):
        fig.t(129,Y(frac),f"{frac:.0%}",22,MUTED,False,"rm")
        fig.line(146,Y(frac),1415,Y(frac))
    for i,year in enumerate(rates.index):
        fig.t(242+i*263,618,str(year),24,NAVY,True,"mm")
    for col,c in [("active",BLUE),("return",RED)]:
        for i,val in enumerate(rates[col]):
            x,y=242+i*263,Y(val)
            if i:fig.line(prev[0],prev[1],x,y,c,5)
            prev=x,y
        for i,val in enumerate(rates[col]):
            x,y=242+i*263,Y(val)
            fig.point(x,y,c,10)
            fig.t(x,y-27,f"{val:.1%}",23,c,True,"mm")
    fig.save()


def persistence():
    x=read("persistence").query("task=='joint' and split=='store_fold'")
    fig=Figure(8,"预测持续复评，V3 排序与专门训练的模型表现接近",
        "AUC for a return followed by reviews in two or more three-month blocks",
        "Gap year on the left. Each forecast uses earlier fully observed outcomes. The V3 score predicts any return.")
    colors=[BLUE,TEAL,RED]
    for j,lab in enumerate(["最后活动  /  Last activity","持续复评  /  Sustained","V3 复评  /  Any return"]):
        x0=62+j*490
        fig.point(x0+10,238,colors[j])
        fig.t(x0+33,238,lab,23,colors[j],True)
    keys=["last_date","durable","v3_return"]
    a=x.pivot(index="gap",columns="model",values="auc")
    axis=lambda v:237+(v-.75)*7700
    for v in [.75,.8,.85,.9]:
        fig.line(axis(v),280,axis(v),584)
        fig.t(axis(v),618,f"{v:.2f}",22,MUTED,False,"mm")
    for j,year in enumerate(a.index):
        y=310+80*j
        fig.t(58,y,str(year),27,NAVY,True)
        vals=a.loc[year,keys].to_numpy()
        for i,val in enumerate(vals):
            X=axis(val)
            c=colors[i]
            fig.point(X,y,c,9)
            fig.t(X+(15 if i==2 else -15),y,f"{val:.3f}",21,c,True,"lm" if i==2 else "rm")
    fig.save()


def monthly():
    d=read("monthly_review").query("split=='store_fold' and share==0.2")
    fig=Figure(9,"首月信息在四个队列中的三个提高了命中数",
        "Sustained returns found when reviewing the top 20% of each new monthly cohort",
        "The first return must occur in the year after the gap. Numbers at right are gains in confirmed cases.")
    for x,lab,c in [(165,"断评年末特征  /  Gap features",BLUE),(760,"加入复评首月  /  First month added",TEAL)]:
        fig.point(x,238,c)
        fig.t(x+23,238,lab,23,c,True)
    for i,gap in enumerate(sorted(d.gap.unique())):
        y=307+87*i
        fig.t(62,y,str(gap),26,NAVY,True)
        rows=d[d.gap==gap].set_index("model")
        for j,(method,c) in enumerate([("gap_features",BLUE),("first_month",TEAL)]):
            value=rows.at[method,"hits"]
            pos=y-15+30*j
            fig.box(202,pos-11,202+value*9.7,pos+11,c)
            fig.t(215+value*9.7,pos,f"{value:,.0f}",23,c,True)
        gain=rows.at["first_month","hits"]-rows.at["gap_features","hits"]
        fig.t(1405,y,f"{gain:+.0f}",28,TEAL if gain>=0 else RED,True,"rm")
    fig.save()


def plan():
    row=read("allocation_plan").query("budget_pct==10").iloc[0]
    fig=Figure(10,"历史演练只生成首批名单，保留第二批名额",
        "The 2022 replay stops before March. The annual outcome remains unknown.",
        "Last complete cutoff 31 December 2021. Records end 19 January 2022. Individual scores stay local.")
    for i,(number,zh,en,tag) in enumerate([
        (row.candidate_n,"候选门店","Eligible restaurants","2021-12-31"),
        (row.first_batch,"首批入选","Initial shortlist","2022-01-01"),
        (row.march_reserved,"预留名额","Reserved places","2022-03-31")]):
        x=284+456*i
        c=TEAL if i==1 else BLUE if i==0 else RED
        fig.t(x,281,tag,26,c,True,"mm")
        fig.line(x-180,328,x+180,328,c,5)
        fig.t(x,396,f"{number:,}",55,c,True,"mm")
        fig.t(x,470,zh,28,NAVY,True,"mm")
        fig.t(x,517,en,23,MUTED,False,"mm")
    fig.t(740,609,"3 月数据不完整     /     March data unavailable",25,RED,True,"mm")
    fig.save()


if __name__=="__main__":
    for build in (schedule,signals,capacity,tradeoff,bias,states,relapse,persistence,monthly,plan):
        build()
    print("Saved",len(OUTPUTS),"bilingual figures.")
