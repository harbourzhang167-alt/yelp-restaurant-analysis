"""Reconcile the reference export, models, figures and both report editions."""
import argparse
import hashlib
import zipfile
import numpy as np
import pandas as pd
from docx import Document
from PIL import Image
from v2 import features, OUT, PRIVATE, CHARTS, read
from reports import make_pages, FILES, meta
from economics import threshold, profits


def require(test, name):
    if not test:
        raise ValueError("V2 validation failed: " + name)


def validate(skip_maps=False):
    inv=read("01_inventory")
    require(len(inv)==14 and inv.table.is_unique and inv["pass"].all() and inv.header_match.all()
            and inv.wrong_width.eq(0).all() and inv.read_rows.eq(inv.listed_rows).all()
            and inv.read_rows.sum()==39688681 and inv.bytes.sum()==12545839977, "export")
    f=features()
    s=meta("03_scope")
    require(len(f)==s["stores"]==52286 and (f.is_open==0).sum()==s["closed"]==17282
            and f.state.eq("AB").sum()==s["ab"]==2410 and f.n_reviews.sum()==4724683, "stores")
    d=read("03_delivery").set_index("attr_delivery")
    require(d.stores.sum()==len(f) and d.closed.sum()==s["closed"] and
            d.loc[["True","False","Unknown"],"stores"].tolist()==[27567,17495,7224], "delivery")
    u=read("03_findingB_univariate")
    require((u.n_true+u.n_false+u.n_unknown).eq(len(f)).all() and
            np.isclose(u.set_index("attribute").loc["delivery","diff"],-0.3345497954),"unknown attributes")
    cities=read("03_cities")
    require(len(cities)==16 and cities.monotonic.sum()==9 and (cities.q4>cities.q1).all()
            and meta("03_spatial_check")["full_distance_checks"]>=200, "city comparisons")
    counts=f[["n_within_0_5km","n_within_1_0km","n_within_2_0km"]].to_numpy()
    require((counts>=0).all() and (np.diff(counts,axis=1)>=0).all() and
            (counts.sum(axis=0)%2==0).all(), "symmetric neighbor counts")
    score=read("03_validation")
    pools=score.query("fold=='pooled'").set_index("model")
    folds=score[score.fold.isin(list("12345"))]
    require(len(folds)==25 and folds.groupby("model").n.sum().eq(len(f)).all() and
            folds.groupby("model").events.sum().eq(s["closed"]).all(),"fold accounting")
    np.testing.assert_allclose(pools.loc[["stars","original17","density16","density_with_unknown"],"AUC"],
                               [.5062601,.7612789,.7653406,.8039442],atol=1e-6)
    tr=read("private/07_traffic_features")
    dec=read("07_traffic_density").set_index("decile")
    tab=read("07_profit_by_density")
    require(len(tr)==dec.n.sum()==51318 and tr.business_id.is_unique and tr.ck_events.sum()==8515582
            and tr.n_within_1_0km.between(tr.band.map(dec.low),tr.band.map(dec.high)).all()
            and tab.n.sum()==15285 and tab.n.sum()==(tr.is_open.eq(0)&tr.price_num.notna()).sum(),"cohorts")
    np.testing.assert_equal(tab[["low","high"]].to_numpy(),dec[["low","high"]].to_numpy())
    np.testing.assert_allclose(dec.median_traffic_per_month,tr.groupby("band").ck_per_month.median())
    np.testing.assert_allclose(read("07_traffic_coefs").set_index("feature").loc[
        ["business_stars","is_delivery","n_within_1_0km"],"pct_effect_per_SD"],
        [19.7663946,-1.7093058,23.1566150],atol=1e-5)
    pr=meta("07_profit")
    np.testing.assert_allclose(tab.net_usd,profits(tab,pr["c"]),atol=1e-6)
    require(abs(threshold(tab,pr["c"])-pr["k"])<1e-8,"rent crossing")
    grid=read("07_sensitivity_grid")
    require(len(grid)==3168 and not grid.duplicated(["c","margin","fixed","k"]).any() and
            (grid.dense_wins==grid.gap.gt(0)).all(), "grid")
    np.testing.assert_allclose(grid.groupby("k").dense_wins.mean(),read("07_sensitivity_shares").share)
    gap=meta("08_scope")
    risk=pd.read_csv(PRIVATE/"08_gap_risk.csv.gz")
    require("is_open" not in risk and len(risk)==gap["rows"]==714771 and
            risk.store.nunique()==gap["stores"]==49763 and risk.gap.sum()==gap["events"]==28175 and
            risk.year.max()==2020 and gap["end"]=="2021Q4" and gap["cutoff"]=="2022-01-19" and
            not risk.loc[risk.gap.eq(1),"store"].duplicated().any() and
            not (risk.gap.eq(1)&risk.store.eq(risk.store.shift(-1))).any(),"quarterly risk set")
    r=read("08_gap_odds").set_index("feature").loc["rating_change"]
    require(r.lo<1<r.hi and abs(r.odds_ratio-1.0010528)<1e-6,"odds interval")
    bt=read("08_backtest")
    a=bt.pivot(index="outcome_year",columns="model",values="AUC")
    require(a.index.tolist()==[2018,2019,2020,2021] and (a.trend<a.level).all() and
            bt.groupby("outcome_year").n.nunique().eq(1).all() and
            np.allclose(bt.events/bt.n,bt.actual),"annual cohorts")
    np.testing.assert_allclose(a.volume,[.82865522,.83848421,.80861652,.82240642],atol=1e-6)
    for filename in OUT.glob("*.csv"):
        cols=set(pd.read_csv(filename,nrows=0).columns)
        require(not cols.intersection({"business_id","user_id","review_id","store"}),filename.name)
    print("Export, cohorts, city folds, sensitivity grid and calendar holdouts passed.")
    for lang in FILES:
        pages=make_pages(lang)
        filename=OUT/f"report-{lang}.docx"
        doc=Document(filename)
        require(len(doc.tables)==8 and len(doc.inline_shapes)==9,"report structure")
        body="\n".join(p.text for p in doc.paragraphs)
        for i,page in enumerate(pages):
            chapter=(OUT/FILES[lang][i//2]).read_text(encoding="utf-8")
            for content in (page.title,page.lead,page.method,page.takeaway):
                require(content in chapter and content in body,"Word and Markdown "+page.title)
            rows=[[c.text for c in r.cells] for r in doc.tables[i].rows]
            require(rows==[page.columns]+page.rows and all(" | ".join(r) in chapter for r in rows),page.title)
        with zipfile.ZipFile(filename) as z:
            embedded={hashlib.sha256(z.read(n)).digest() for n in z.namelist() if n.startswith("word/media/")}
        figures=["fig20_method_chain.png"]+[page.fig for page in pages]
        require(embedded=={hashlib.sha256((CHARTS/x).read_bytes()).digest() for x in figures},"embedded images")
    imgs=sorted(CHARTS.glob("fig*.png"))
    core=[x for x in imgs if int(x.name[3:5]) not in range(14,20)]
    require(sorted(int(x.name[3:5]) for x in core)==list(range(1,14))+list(range(20,33)),
            "one core chart for each non-map figure number")
    if not skip_maps:
        numbers=sorted(int(x.name[3:5]) for x in imgs if x not in core)
        require(numbers==[14,15]+[16]*3+[17]*3+[18]*8+[19]*2,"map panels")
        audit=meta("05_coordinate_check")
        require(audit["inside"]+audit["outside"]==len(f) and
                audit["outside"]==audit["outside_ab"]+audit["outside_other"] and
                audit["mapped"]==read("05_state_summary").restaurants.sum()==49871,"map population")
        maps=sorted((CHARTS/"basemap").glob("*.jpg"))
        require(len(maps)==36,"basemap set")
        imgs+=maps + sorted((CHARTS/"metro").glob("metro*.png"))
    else:
        imgs=core
    for path in imgs:
        with Image.open(path) as im:
            require(im.width>700 and im.height>500,path.name)
            im.verify()
    print(f"Verified {len(imgs)} figures, 8 chapters, 2 DOCX files and 18 embedded figures.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skip-maps",action="store_true")
    validate(p.parse_args().skip_maps)
