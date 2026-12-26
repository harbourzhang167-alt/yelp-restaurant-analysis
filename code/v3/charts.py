"""Build V3's bilingual figures solely from the published aggregate tables."""
from functools import lru_cache
from PIL import Image,ImageDraw
import numpy as np
import pandas as pd
from panel import CHARTS,read
from chartkit import font

OUTPUTS=["01_recency.png","02_overlap.png","03_warning.png","04_recovery.png",
         "05_capacity.png","06_calibration.png","07_reliability.png","08_cutoffs.png"]
INK,SLATE,RULE,TEAL,BLUE,RED="#16344B","#4E6679","#D7E3E8","#00746B","#2C6097","#B2472C"
BG,PALE="#FFFFFF","#EDF4F6"
F=lru_cache(maxsize=48)(font)


class Figure:
    def __init__(self,i,zh,en,note):
        self.i=i
        self.img=Image.new("RGB",(1480,760),BG)
        self.d=ImageDraw.Draw(self.img)
        self.d.rectangle((0,0,1480,9),fill=TEAL)
        self.txt(58,47,"YELP     /     RESTAURANT ACTIVITY                                 V3     /     "+str(i).zfill(2),20,TEAL,True)
        self.txt(1420,47,"餐厅平台活动研究",20,SLATE,False,"rm")
        self.txt(56,102,zh,37,INK,True)
        self.txt(58,156,en,25,SLATE)
        self.line(58,192,1422,192)
        self.line(58,688,1422,688)
        self.txt(58,721,note,20,SLATE)

    def txt(self,x,y,s,size=23,color=INK,bold=False,anchor="lm"):
        f=F(size,bold)
        rect=self.d.textbbox((x,y),str(s),font=f,anchor=anchor)
        if min(rect[:2])<0 or rect[2]>=1480 or rect[3]>=760:
            raise ValueError((self.i,s,rect))
        self.d.text((x,y),str(s),font=f,fill=color,anchor=anchor)

    def line(self,x,y,u,v,color=RULE,w=2):
        self.d.line((x,y,u,v),fill=color,width=w)

    def dot(self,x,y,r,c):
        self.d.ellipse((x-r,y-r,x+r,y+r),fill=c)

    def save(self):
        CHARTS.mkdir(exist_ok=True,parents=True)
        self.img.save(CHARTS/OUTPUTS[self.i-1])


def signals():
    data=read("when").set_index("when")
    p=Figure(1,"断评期间最近一次平台活动越晚，次年复评比例越高",
        "Share receiving a new review, by last check-in or tip during a year without reviews",
        "9,939 stores with a gap in 2018–2020      /      One annual cohort per store      /      Outcome observed through 2021")
    p.txt(60,240,"末次活动     /     Last signal",22,SLATE,True)
    p.txt(400,240,"次年复评     /     Review next year",22,SLATE,True)
    p.txt(1414,240,"复评数 / 样本数",22,SLATE,True,"rm")
    for i,(key,label) in enumerate([("none","无记录     /     None"),("H1_only","上半年     /     Jan–Jun"),
                                     ("last_Q3","第三季     /     Jul–Sep"),("last_Q4","第四季     /     Oct–Dec")]):
        r=data.loc[key]
        y=323+i*92
        c=BLUE if i==0 else TEAL
        p.txt(60,y,label,26,INK,True)
        p.d.rectangle((400,y-20,1030,y+20),fill=PALE)
        p.d.rectangle((400,y-20,400+r.rate*630,y+20),fill=c)
        p.txt(1150,y,f"{r.rate:.1%}",29,c,True,"rm")
        p.txt(1414,y,f"{r.back:,.0f} / {r.n:,.0f}",25,SLATE,False,"rm")
    p.save()
    p=Figure(2,"每年约四分之一的断评门店仍有打卡或短评",
        "Other Yelp activity among restaurants with no reviews in the outcome year",
        "All rows use the same eligibility rule. Each bar represents 100% of the stores without reviews that year.")
    p.txt(60,242,"断评年 / Year",22,SLATE,True)
    p.txt(276,242,"有其他活动 / Active",22,TEAL,True)
    p.txt(685,242,"三类记录均无 / No signal",22,BLUE,True)
    p.txt(1412,242,"有活动 / 断评门店",22,SLATE,True,"rm")
    for j,r in enumerate(read("silence").itertuples()):
        y=323+j*92
        x=276+r.other_rate*816
        p.txt(68,y,r.year,28,INK,True)
        p.d.rectangle((276,y-26,x,y+26),fill=TEAL)
        p.d.rectangle((x+3,y-26,1092,y+26),fill=BLUE)
        p.txt((276+x)/2,y,f"{r.other_rate:.1%}",24,BG,True,"mm")
        p.txt((1092+x)/2,y,f"{1-r.other_rate:.1%}",24,BG,True,"mm")
        p.txt(1412,y,f"{r.other:,} / {r.no_reviews:,}",25,SLATE,False,"rm")
    p.save()


def ranking():
    a=read("backtests").set_index(["target","split","outcome","model"])
    p=Figure(3,"按最近两年训练，断评预警排序在四轮回测中均有改善",
        "Next-year review gap AUC on held-out stores. Higher values indicate better ranking.",
        "Quarterly reviews = V2      /      Add dates = finer review timing      /      All signals = reviews, check-ins and tips")
    labels=["年份 / Year","V2","加日期 / Dates","加打卡 / Check-ins","三类 / All signals","近两年 / Recent"]
    for k,(x,l) in enumerate(zip([70,363,612,892,1150,1412],labels)):
        p.txt(x,245,l,21,SLATE,True,"rm" if k else "lm")
    for j,yr in enumerate(range(2018,2022)):
        y=325+92*j
        p.d.rounded_rectangle((55,y-36,1425,y+36),10,fill=PALE if j%2==0 else "#F7F9FB")
        p.txt(70,y,str(yr),27,INK,True)
        for x,m in zip([363,612,892,1150,1412],["v2","reviews","reviews_check","earlier","recent2"]):
            p.txt(x,y,f"{a.loc[('silent','store_fold',yr,m),'AUC']:.4f}",27,TEAL if m=="recent2" else INK,m in ("recent2","v2"),"rm")
    p.save()
    p=Figure(4,"加入断评期间的活动记录后，更容易识别次年复评的门店",
        "Ranking next-year review returns, before and after adding activity during the gap year",
        "AUC on held-out stores      /      Earlier history includes all three streams      /      The outcome is at least one review.")
    p.txt(60,237,"复评年 / Year",22,SLATE,True)
    p.txt(300,237,"仅中断前 / Earlier history",22,BLUE,True)
    p.txt(683,237,"加入中断年 / With gap activity",22,TEAL,True)
    p.txt(1414,237,"AUC 增量 / Gain",22,SLATE,True,"rm")
    X=lambda a:280+900*(a-.68)/.20
    for z in [.70,.75,.80,.85]:
        p.line(X(z),278,X(z),608)
        p.txt(X(z),642,f"{z:.2f}",21,SLATE,False,"mm")
    for i,yr in enumerate([2019,2020,2021]):
        y=332+i*109
        left,right=[a.loc[("back","store_fold",yr,m),"AUC"] for m in ("earlier","daily")]
        p.txt(65,y,yr,27,INK,True)
        p.line(X(left),y,X(right),y,"#94B0BB",6)
        p.dot(X(left),y,12,BLUE)
        p.dot(X(right),y,12,TEAL)
        p.txt(X(left)-24,y,f"{left:.3f}",24,BLUE,True,"rm")
        p.txt(X(right)+24,y,f"{right:.3f}",24,TEAL,True)
        p.txt(1414,y,f"{right-left:+.3f}",27,TEAL,True,"rm")
    p.save()

def capacity():
    p=Figure(5,"复核范围扩大，模型与日期规则的差距随之变化",
        "Precision gain from the recovery model over sorting by most recent platform activity",
        "Percentage points      /      95% paired bootstrap intervals      /      2,000 draws within outcome year, keeping predictions fixed")
    x=read("rule_comparison").query("model=='daily'")
    p.txt(60,235,"名单占比 / Share",22,SLATE,True)
    p.txt(336,235,"模型命中率差 / Precision difference",22,SLATE,True)
    p.txt(1413,235,"百分点 / pp",22,SLATE,True,"rm")
    X=lambda i:330+(i+5)*79
    for v in [-4,-2,0,2,4,6]:
        p.line(X(v),276,X(v),610,SLATE if v==0 else RULE,3 if v==0 else 1)
        p.txt(X(v),646,str(v),20,SLATE,False,"mm")
    for j,r in enumerate(x.itertuples()):
        y=295+49*j
        c=TEAL if r.lo>0 else BLUE
        p.txt(68,y,f"{r.share:.0%}",23,INK,True)
        p.line(X(r.lo*100),y,X(r.hi*100),y,c,4)
        for q in (r.lo,r.hi):
            p.line(X(q*100),y-9,X(q*100),y+9,c,3)
        p.dot(X(r.diff*100),y,9,c)
        p.txt(1410,y,f"{r.diff*100:+.2f}",25,c,True,"rm")
    p.save()


def calibration():
    b=read("backtests").set_index(["target","split","outcome","model"])
    p=Figure(6,"年度平均预测偏差在不同年份会改变方向",
        "Mean forecast minus observed rate, in percentage points. Positive values indicate overprediction.",
        "Blue = below observed       /       Rust = above observed       /       Calibration uses only the two preceding outcome years.")
    for j,(task,title,years,raw) in enumerate([("silent","评论中断 / Gap",range(2018,2022),"earlier"),
                                                ("back","恢复评论 / Return",range(2019,2022),"daily")]):
        x0=60+j*700
        p.txt(x0,238,title,26,INK,True)
        for k,title in enumerate(["全年份 / Full","近两年 / Recent","校准 / Cal."]):
            p.txt(x0+200+175*k,305,title,20,SLATE,True,"mm")
        for i,yr in enumerate(years):
            y=377+i*76
            p.txt(x0,y,yr,23,INK,True)
            for k,m in enumerate([raw,"recent2","calibrated"]):
                x=x0+200+175*k
                bias=100*b.loc[(task,"store_fold",yr,m),"bias"]
                c=BLUE if bias<=0 else RED
                rgb=tuple(int(c[n:n+2],16) for n in [1,3,5])
                fill=tuple(int(255-(255-v)*min(.36,.07+.03*abs(bias))) for v in rgb)
                p.d.rounded_rectangle((x-82,y-32,x+82,y+32),7,fill)
                p.txt(x,y,f"{bias:+.2f}",26,c,True,"mm")
    p.save()
    p=Figure(7,"按预测概率分组，检查实际发生比例",
        "Observed frequency by probability band, pooled over held-out years",
        "Dots show occupied 10-point probability bands with at least 30 forecasts. The diagonal marks perfect agreement.")
    b=read("calibration_bins").query("split=='store_fold'").copy()
    b["sum_pred"]=b.predicted*b.n
    p.dot(108,239,9,BLUE)
    p.txt(133,239,"全历史模型 / Full history",21,BLUE,True)
    p.dot(536,239,9,RED)
    p.txt(560,239,"历史校准 / Recalibrated",21,RED,True)
    p.txt(1412,239,"纵轴为实际比例 / Observed",21,SLATE,False,"rm")
    for j,(task,title,raw) in enumerate([("silent","断评 / Gap","earlier"),("back","复评 / Return","daily")]):
        x0=152+j*688
        X=lambda v:x0+533*v
        Y=lambda v:595-281*v
        for tick in (0,.25,.5,.75,1):
            p.line(X(0),Y(tick),X(1),Y(tick),RULE)
            p.txt(x0-13,Y(tick),f"{tick:.0%}",18,SLATE,False,"rm")
            p.txt(X(tick),620,f"{tick:.0%}",18,SLATE,False,"mm")
        p.line(X(0),Y(0),X(1),Y(1),"#8AA0AE",3)
        p.txt(x0,281,title,22,INK,True)
        p.txt(x0+265,658,"预测概率 / Predicted",20,SLATE,False,"mm")
        for m,c in [(raw,BLUE),("calibrated",RED)]:
            g=b[(b.target==task)&(b.model==m)].groupby("bin")[["n","sum_pred","events"]].sum()
            pts=[(X(r.sum_pred/r.n),Y(r.events/r.n)) for r in g.itertuples() if r.n>=30]
            p.d.line(pts,fill=c,width=3)
            for x,y in pts:
                p.dot(x,y,9 if m==raw else 6,c)
                if m==raw:p.dot(x,y,4,BG)
    p.save()


def origin():
    a=read("forecast_summary").set_index("target")
    p=Figure(8,"两个预测任务共用同一个观察截止日",
        "Two historical scoring lists at 31 December 2021. The 2022 outcomes are unverified.",
        "Eligibility requires five cumulative reviews by the end of the two active years. Model scores and store identifiers stay local.")
    for k,y in enumerate([2019,2020,2021,2022]):
        p.txt(461+k*265,247,y,26,SLATE,True,"mm")
    for i,(target,label) in enumerate([("silent","断评 / Gap"),("back","复评 / Return")]):
        y=360+i*184
        p.txt(62,y-20,label,26,INK,True)
        p.txt(62,y+23,f"{a.loc[target,'n']:,} stores",23,SLATE)
        for k in range(4):
            cells=["optional","active","active","gap?"] if i==0 else ["active","active","gap","back?"]
            zh,en,c={"optional":("不限","Unrestricted",SLATE),"active":("有评论","Reviewed",BLUE),
                     "gap":("无评论","No reviews",RED),"gap?":("会断评吗？","Review gap?",TEAL),
                     "back?":("会复评吗？","Return?",TEAL)}[cells[k]]
            x=461+k*265
            p.d.rounded_rectangle((x-121,y-61,x+121,y+61),10,fill="#EAF5F3" if k==3 else PALE)
            p.txt(x,y-19,zh,25,c,True,"mm")
            p.txt(x,y+22,en,21,c,False,"mm")
    p.line(1124,219,1124,648,TEAL,3)
    p.save()


if __name__=="__main__":
    signals()
    ranking()
    capacity()
    calibration()
    origin()
    print("Built",len(OUTPUTS),"figures")
