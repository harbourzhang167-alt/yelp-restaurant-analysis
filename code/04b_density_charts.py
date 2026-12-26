"""Figures 11–13. Use every eligible city and actual observed closure shares."""
from plate import Plate, read
from v2 import features, city_key
import numpy as np
import os
from chartkit import ACCENT, ACCENT2, ACCENT3, GRID, INK, MUTED, WARN, font
from PIL import Image, ImageDraw
from v2 import CHARTS as IMG

d=read("03_density")
p=Plate(11,"门店密度与快照关闭占比","Closure shares across all locations, including venues without check-ins",
        "All stores     •     Groups based on other sampled locations within 1 km, including closed venues.")
p.series([f"D{x}" for x in d.band],d.closure,"全部门店     /     All listings")
p.finish("true_density_deciles")

d=read("03_cities")
p=Plate(12,"同一城市内的稀疏区和密集区","Lowest and highest density quartiles within each city",
        "Every normalized city with at least 400 stores     •     Grouped within state or province.")
p.paired(d.place,d.q1,d.q4,["Q1  ·  sparse","Q4  ·  dense"])
p.finish("density_within_city")
feat=features()


def fig13():
    """Spatial scatter for one metro: colour = closed, size = 1km density."""
    city = "Philadelphia"
    s = feat[city_key(feat) == 'PA|philadelphia'].dropna(subset=["latitude", "longitude"]).copy()
    if s.empty:
        city = feat.city.value_counts().index[0]
        s = feat[city_key(feat) == 'PA|philadelphia'].copy()
    W, H = 980, 900
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)
    d.text((40, 26), f"图 13｜{city} 的样本餐厅分布与营业状态",
           font=font(23, True), fill=INK)
    d.text((40, 60), f"{len(s):,} 家餐厅按真实经纬度落点，点大小 = 1 公里内其他样本店数，红=已关闭，绿=营业中",
           font=font(14), fill=MUTED)

    pad_l, pad_r, pad_t, pad_b = 80, 320, 110, 80
    la0, la1 = s.latitude.min(), s.latitude.max()
    lo0, lo1 = s.longitude.min(), s.longitude.max()

    def X(lon):
        return pad_l + (lon - lo0) / (lo1 - lo0) * (W - pad_r - pad_l)

    def Y(lat):
        return H - pad_b - (lat - la0) / (la1 - la0) * (H - pad_b - pad_t)

    d.rectangle([pad_l, pad_t, W - pad_r, H - pad_b], outline=GRID)
    mx = max(s["n_within_1_0km"].max(), 1)
    # draw open first, closed on top, and keep points small so dense clusters stay legible
    order = s.sort_values("is_open", ascending=False)
    for _, r in order.iterrows():
        rad = 1.6 + 3.4 * (r["n_within_1_0km"] / mx) ** 0.4
        col = (193, 85, 59) if r.is_open == 0 else (91, 140, 90)
        x, y = X(r.longitude), Y(r.latitude)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)
    # legend
    lx = W - pad_r + 24
    d.text((lx, pad_t + 6), "图例", font=font(16, True), fill=INK)
    d.ellipse([lx, pad_t + 40, lx + 14, pad_t + 54], fill=(193, 85, 59))
    d.text((lx + 24, pad_t + 38), "已关闭", font=font(14), fill=INK)
    d.ellipse([lx, pad_t + 70, lx + 14, pad_t + 84], fill=(91, 140, 90))
    d.text((lx + 24, pad_t + 68), "营业中", font=font(14), fill=INK)
    d.text((lx, pad_t + 112), "点大小 = 1km 内", font=font(13), fill=MUTED)
    d.text((lx, pad_t + 132), "其他样本店数", font=font(13), fill=MUTED)
    for k, nb in enumerate([10, 100, 400]):
        rad = 1.6 + 3.4 * (nb / mx) ** 0.4
        cy = pad_t + 180 + k * 36
        d.ellipse([lx + 6 - rad, cy + 6 - rad, lx + 6 + rad, cy + 6 + rad], fill=MUTED)
        d.text((lx + 26, cy - 2), f"{nb} 家", font=font(12), fill=MUTED)
    # stats
    hi = s[s["n_within_1_0km"] > s["n_within_1_0km"].quantile(0.75)]
    lo = s[s["n_within_1_0km"] <= s["n_within_1_0km"].quantile(0.25)]
    d.text((40, H - 58),
           f"{city}：最密集四分位关闭率 {(1-hi.is_open.mean())*100:.1f}%（n={len(hi):,}）"
           f" vs 最稀疏四分位 {(1-lo.is_open.mean())*100:.1f}%（n={len(lo):,}）",
           font=font(15, True), fill=ACCENT2)
    d.text((40, H - 32), "注：坐标为该数据集内的门店定位，仅用于展示空间聚集程度",
           font=font(13), fill=MUTED)
    img.save(os.path.join(IMG,"fig13_density_map.png"))

fig13()
