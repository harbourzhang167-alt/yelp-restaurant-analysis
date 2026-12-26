"""Bilingual, data-bound chart primitives shared by both editions."""
from functools import lru_cache
import json
import numpy as np
from PIL import Image, ImageDraw
from chartkit import font
from v2 import OUT, CHARTS, read

W,H = 1480,920
ink, muted, rule = "#142e44","#526a7c","#d5e1e4"
blue, rust, teal, gold = "#255d99","#b1422a","#00776a","#ab671c"
fnt = lru_cache(maxsize=80)(font)


def info(key):
    return json.loads((OUT/(key+".json")).read_text(encoding="utf-8"))


class Plate:
    def __init__(self, no, zh, en, note):
        self.no = no
        self.image = Image.new("RGB",(W,H),"white")
        self.d = ImageDraw.Draw(self.image)
        self.d.rectangle((0,0,W,9),fill=teal)
        self.text(65,48,f"YELP     /     RESTAURANT STUDY                                      V2     •     FIG. {no:02d}",19,teal,True)
        self.text(1412,48,"餐厅经营研究     /     数据分析",19,muted,False,"rm")
        self.text(62,106,zh,37,ink,True)
        self.text(65,166,en,24,muted)
        self.d.line((65,203,1415,203),rule,2)
        self.d.line((65,831,1415,831),rule,2)
        self.text(65,872,note,19,muted)

    def text(self,x,y,text,size=22,color=ink,bold=False,anchor="lm"):
        text = str(text)
        fontobj = fnt(size,bold)
        bounds = self.d.textbbox((x,y),text,font=fontobj,anchor=anchor)
        if min(bounds[:2])<0 or bounds[2]>W or bounds[3]>H:
            raise ValueError((self.no,text,bounds))
        self.d.text((x,y),text,font=fontobj,fill=color,anchor=anchor)

    def dot(self,x,y,r,c):
        self.d.ellipse((x-r,y-r,x+r,y+r),c,"white",2)

    def finish(self,slug):
        CHARTS.mkdir(exist_ok=True,parents=True)
        self.image.save(CHARTS/f"fig{self.no:02d}_{slug}.png")

    def bars(self,labels,values,fmt="{:.1%}",lower=None,upper=None,ref=0,color=blue):
        vals = np.array(values)
        low = min(ref,min(lower if lower is not None else vals))
        high = max(ref,max(upper if upper is not None else vals))
        def x(v):
            return 410+790*(v-low)/max(high-low,1e-10)
        self.d.line((x(ref),230,x(ref),800),muted,2)
        step = 557/len(vals)
        for i,(label,v) in enumerate(zip(labels,vals)):
            y = 240+(i+.5)*step
            a,b = sorted((x(ref),x(v)))
            co = color if v>=ref else teal
            self.text(65,y,label,min(24,int(step*.60)),ink)
            h = min(18,step*.23)
            self.d.rectangle((a,y-h,b,y+h),co)
            if lower is not None:
                for xx in (x(lower[i]),x(upper[i])):
                    self.d.line((xx,y-h-3,xx,y+h+3),ink,3)
                self.d.line((x(lower[i]),y,x(upper[i]),y),ink,4)
            self.text(1405,y,fmt.format(v),min(25,int(step*.62)),co,True,"rm")

    def series(self,labels,values,title,fmt="{:.1%}",color=blue,top=250,bottom=742,axis=True):
        self.text(68,top,title,23,color,True)
        vals = np.asarray(values)
        lo,hi = min(vals.min(),0),max(vals.max(),0)
        def y(v):
            return bottom-(bottom-top-58)*(v-lo)/max(hi-lo,1e-10)
        self.d.line((72,y(0),1410,y(0)),rule,3)
        dx = 1335/len(vals)
        for i,v in enumerate(vals):
            x = 75+dx*(i+.5)
            co = color if v>=0 else rust
            a,b = sorted((y(v),y(0)))
            self.d.rectangle((x-dx*.27,a,x+dx*.27,b),co)
            self.text(x,a-23 if v>=0 else b+19,fmt.format(v),21,co,True,"mm")
            if axis:
                self.text(x,bottom+50,labels[i],20,ink,False,"mm")

    def paired(self,labels,a,b,legend,fmt="{:.1%}"):
        self.text(405,240,legend[0],21,blue,True)
        self.text(875,240,legend[1],21,rust,True)
        lo,hi = min(min(a),min(b),0),max(max(a),max(b))
        def x(v):
            return 405+710*(v-lo)/max(hi-lo,1e-10)
        step = 535/len(labels)
        for i,(label,u,v) in enumerate(zip(labels,a,b)):
            y = 270+step*(i+.5)
            self.text(65,y,label,min(22,int(step*.65)))
            self.d.line((x(u),y,x(v),y),rule,6)
            self.dot(x(u),y,9,blue)
            self.dot(x(v),y,9,rust)
            self.text(1252,y,fmt.format(u),21,blue,True,"rm")
            self.text(1407,y,fmt.format(v),21,rust,True,"rm")
