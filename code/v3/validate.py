"""Verify the fixed V3 release against saved holdouts, tables and reports."""
from argparse import ArgumentParser
from pathlib import Path
import re
from zipfile import ZipFile

from docx import Document
import numpy as np
import pandas as pd
from PIL import Image

import panel
from backtest import PRIMARY, YEARS, SHARES
from calibration import apply_map
from charts import OUTPUTS

ROWS = dict(adjusted=3, backtests=83, calibration_audit=70, calibration_bins=796,
            calibration_summary=12, capacity=721, effect_sizes=2, forecast_summary=2,
            inputs=3, markets=11, precision_uncertainty=12, prior_mode=4,
            rule_comparison=14, silence=4, strata=24, stream=4, when=4)
ROWS["return"] = 12
FILES = ["FINDINGS.md", "FINDINGS_EN.md", "report-zh.docx", "report-en.docx"]
SPLITS = ("store_fold", "city_fold")
KEY = ["target", "split", "outcome", "model"]


def require(check, msg):
    if not check:
        raise ValueError(msg)


def equal(x, y, label):
    np.testing.assert_allclose(np.asarray(x, float), np.asarray(y, float),
                               atol=2e-10, rtol=2e-10, equal_nan=False, err_msg=str(label))


def verify_aggregates(tables):
    for name, count in ROWS.items():
        t = tables[name]
        require(len(t) == count and not t.isna().any().any(), name + " shape or missing value")
        forbidden = {"business_id", "review_id", "user_id", "text", "name", "address",
                     "store", "latitude", "longitude", "phone", "email"}
        require(not forbidden.intersection(t.columns.str.lower()), name + " record fields")
    gaps = tables["silence"]
    back = tables["return"].query("signal == 'all'")
    equal([gaps.n.sum(), gaps.no_reviews.sum(), gaps.other.sum(), back.n.sum(), back.back.sum()],
          [115350, 13882, 3449, 9939, 2893], "cohort totals")
    equal(gaps.no_reviews, gaps.no_signals + gaps.other, "signal coverage")
    equal(gaps.no_reviews.iloc[:-1], back.n, "follow-up years")
    for k in ["stream", "when"]:
        t = tables[k]
        equal([t.n.sum(), t.back.sum()], [9939, 2893], k)
    a = tables["inputs"]
    equal(a.usable + a.excluded_2022, a.records, "partial year excluded")
    require(a["last"].str.startswith("2022-01-19").all(), "data vintage")
    stats = tables["backtests"].set_index(KEY)
    require(stats.index.is_unique, "duplicate backtest")
    bins = tables["calibration_bins"]
    require(not bins.duplicated(KEY+["bin"]).any() and bins.bin.between(0, 9).all(), "bins")
    equal(bins.actual * bins.n, bins.events, "bin events")
    bins = bins.assign(error=(bins.predicted-bins.actual).abs()*bins.n,
                       expected=bins.predicted*bins.n)
    sums = bins.groupby(KEY)[["n", "events", "expected", "error"]].sum().loc[stats.index]
    equal(sums[["n", "events"]], stats[["n", "events"]], "annual samples")
    equal(sums.error/sums.n, stats.ECE, "annual ECE")
    equal(sums.expected/sums.n, stats.predicted, "annual forecast mean")
    equal(stats.actual, stats.events/stats.n, "observed rate")
    equal(stats.bias, stats.predicted-stats.actual, "annual bias")
    for r in tables["calibration_summary"].itertuples():
        name = PRIMARY[r.target] if r.method == "raw" else r.method
        rows = stats.xs((r.target, r.split, name), level=["target", "split", "model"])
        equal(sorted(rows.index), YEARS[r.target], "test years")
        equal(rows.n.sum(), r.n, "pooled sample size")
        cols = rows[["Brier", "log_loss", "ECE", "bias"]].abs()
        equal(np.average(cols, axis=0, weights=rows.n),
              [r.Brier, r.log_loss, r.annual_ECE, r.mean_abs_year_bias], "annual weighting")
    cap = tables["capacity"]
    require(not cap.duplicated(KEY+["share"]).any(), "duplicate capacity row")
    equal(sorted(cap.share.unique()), SHARES, "budgets")
    equal(cap.selected, np.ceil(cap.n * cap.share), "budget sizes")
    equal(cap.hits, cap.precision * cap.selected, "precision")
    equal(cap.hits, cap.recall * cap.events, "recall")
    top = cap[cap.share == .1].set_index(KEY).loc[stats.index]
    equal(top.precision, stats.top10pct_rate, "top decile")
    hit = cap.query("split == 'store_fold' and target == 'silent' and share == .1")
    equal(hit.groupby("model").hits.sum().loc[["v2", "recent2"]], [5079, 5704], "warning hits")
    for r in tables["rule_comparison"].itertuples():
        rows = cap[(cap.target == "back") & (cap.split == "store_fold") & (cap.share == r.share)]
        total = rows.groupby("model")[["hits", "selected"]].sum()
        equal([r.model_hits, r.rule_hits, r.selected],
              [total.loc[r.model, "hits"], total.loc["last_date", "hits"],
               total.loc[r.model, "selected"]], "comparison by budget")
        equal(r.diff, (r.model_hits-r.rule_hits)/r.selected, "precision gain")
    audit = tables["calibration_audit"]
    equal(audit["first"], audit.outcome-2, "start of calibration")
    equal(audit["last"], audit.outcome-1, "end of calibration")
    require(not audit.duplicated(KEY[:3]+["fold"]).any(), "duplicate audit row")
    require(audit.fold.between(0, 4).all(), "fold number")
    f = tables["forecast_summary"]
    require(f.status.eq("unverified").all() and f.as_of.eq("2021-12-31").all()
            and f.year.eq(2022).all(), "historical forecast status")
    equal(f.set_index("target").n.loc[["silent", "back"]], [27783, 3943], "forecast sizes")
    print("Verified all 18 aggregate tables, 83 annual results and 721 budget rows.")


def verify_reports():
    from chapters import pages
    base = panel.OUT
    chart_bytes = []
    for filename in OUTPUTS:
        path = base/"charts"/filename
        with Image.open(path) as img:
            require(img.size == (1480, 760) and img.format == "PNG", filename)
            img.verify()
        chart_bytes.append(path.read_bytes())
    for lang, filename in zip(("zh", "en"), FILES[:2]):
        docpath = base/f"report-{lang}.docx"
        doc = Document(docpath)
        md = (base/filename).read_text(encoding="utf-8")
        sections = pages(lang)
        require(len(doc.tables) == len(doc.inline_shapes) == len(sections) == 8, filename)
        with ZipFile(docpath) as z:
            require(z.testzip() is None, "Damaged report")
            require(not any(b'TargetMode="External"' in z.read(n)
                            for n in z.namelist() if n.endswith(".rels")), "External link in Word")
        text = [p.text for p in doc.paragraphs]
        for i, (page, tbl, shape) in enumerate(zip(sections, doc.tables, doc.inline_shapes)):
            rel = shape._inline.graphic.graphicData.pic.blipFill.blip.embed
            require(doc.part.related_parts[rel].blob == chart_bytes[i], "Word chart mismatch")
            require(f"](charts/{OUTPUTS[i]})" in md, "Markdown chart mismatch")
            for field in (page.title, page.lead, page.method, page.decision):
                require(field in text and field in md, f"Text mismatch {lang} {i+1}")
            rows = [list(page.columns)] + [list(row) for row in page.rows]
            require([[c.text for c in row.cells] for row in tbl.rows] == rows, "Word table")
            for row in rows:
                require("| " + " | ".join(row) + " |" in md, "Markdown table")
        for link in re.findall(r"\]\(([^)]+)\)", md):
            require((base/link).is_file() and (base/link).resolve().is_relative_to(base.resolve()),
                    "Unresolved link " + link)
    print("Verified both Word and Markdown reports including all tables and embedded figures.")


def verify_scores(y, prob, row, budget, name):
    require(np.isfinite(prob).all() and ((prob > 0) & (prob < 1)).all(), "invalid probability")
    # Compute AUC from concordant pairs, with half credit for ties.
    _, group = np.unique(prob, return_inverse=True)
    positive = np.bincount(group, weights=y)
    negative = np.bincount(group, weights=1-y)
    concordant = np.dot(positive, negative.cumsum() - .5*negative)
    auc = concordant / (positive.sum()*negative.sum())
    logloss = -np.log(np.where(y == 1, prob, 1-prob)).mean()
    ece = np.abs(np.bincount((10*prob).astype(int), weights=prob-y)).sum()/len(y)
    equal([len(y), y.sum(), auc, prob.mean(), ((prob-y)**2).mean(), logloss, ece],
          [row.n, row.events, row.AUC, row.predicted, row.Brier, row.log_loss, row.ECE], name)
    sizes = (positive+negative)[::-1]
    pos = positive[::-1]
    for b in budget.itertuples():
        picked = np.clip(b.selected - (sizes.cumsum()-sizes), 0, sizes)
        equal(np.dot(picked/sizes, pos), b.hits, name)


def verify_private(tables):
    def get(name):
        return pd.read_csv(panel.PRIVATE/f"{name}.csv.gz", float_precision="round_trip")
    frame = get("panel")
    hold = get("holdouts")
    require(len(frame) == 269836 and len(hold) == 250578, "Private sample count")
    require(not frame.duplicated(["business_id", "year"]).any(), "Duplicate store-year")
    require((frame.history >= 5).all() and (frame.count_prev > 0).all(), "Eligibility")
    require(frame.groupby("business_id").location.nunique().max() == 1, "Unstable city")
    for split, key in zip(SPLITS, ("business_id", "location")):
        require(frame.groupby(key)[split].nunique().max() == 1, "Group leakage")
    known = frame.target_year <= 2021
    equal(frame.loc[known, "silent"], frame.loc[known, "r_next"].eq(0), "gap labels")
    known_back = frame.silent.eq(1) & (frame.target_year < 2021)
    equal(frame.loc[known_back, "back"], frame.loc[known_back, "r_later"].gt(0), "return labels")
    require(frame.loc[~known, "silent"].isna().all() and
            frame.loc[~known_back, "back"].isna().all(), "Right censoring")
    audit = tables["calibration_audit"].set_index(KEY[:3]+["fold"])
    stats = tables["backtests"].set_index(KEY)
    budgets = tables["capacity"].set_index(KEY).sort_index()
    fc = tables["forecast_summary"].set_index("target")
    ids = set()
    for task in PRIMARY:
        data = frame if task == "silent" else frame[frame.silent == 1]
        years = data.target_year + int(task == "back")
        for split in SPLITS:
            for yr in YEARS[task]:
                k = (task, split, yr)
                q = hold[(hold.target == task) & (hold.split == split) & (hold.outcome == yr)]
                test = data[years == yr].set_index("business_id")
                require(test.index.is_unique, "duplicate test store")
                require(q.business_id.is_unique and len(test) == len(q), "Duplicate or missing prediction")
                ref = test.loc[q.business_id]
                equal(ref[split], q.fold, k)
                equal(ref[task], q.observed, k)
                prior = data[years.between(yr-2, yr-1)]
                for f in range(5):
                    before = prior[prior[split] != f]
                    a = audit.loc[k+(f,)]
                    group = q[q.fold == f]
                    equal([len(before), before[task].sum(), len(group)],
                          [a.n, a.events, a.test_n], "calibration sample")
                    equal(apply_map(group.raw, a.intercept, a.slope), group.calibrated, "mapping")
                for col in ("raw", "calibrated", "recent2"):
                    index = k+(PRIMARY[task] if col == "raw" else col,)
                    verify_scores(q.observed.to_numpy(), q[col].to_numpy(),
                                  stats.loc[index], budgets.loc[[index]], index)
        s = get(task + "_2022")
        f = fc.loc[task]
        rank = "recent2" if task == "silent" else "raw"
        require(len(s) == f.n and s.business_id.is_unique and s.status.eq("unverified").all()
                and s.as_of.eq(f.as_of).all() and s.outcome_year.eq(2022).all()
                and s.rank_source.eq(rank).all() and f.rank_source == rank, "Forecast status")
        require(set(s.business_id) == set(data.loc[years == 2022, "business_id"])
                and ids.isdisjoint(s.business_id), "Forecast population")
        ids.update(s.business_id)
        require(s[rank].is_monotonic_decreasing, "Ranking")
        equal(s["rank"], np.arange(1, len(s)+1), "Order")
        equal(sorted(s.rank_by_date), s["rank"], "Date order")
        days = s.sort_values("rank_by_date").last_activity_days
        require(days.is_monotonic_increasing if task == "back" else days.is_monotonic_decreasing,
                "Date ranking direction")
        equal(s.date_top20, s.rank_by_date <= f.top20, "Date list size")
        for pct in (10, 20, 30):
            col = f"top{pct}"
            equal(s[col], s["rank"] <= np.ceil(len(s)*(pct/100)), col)
            equal(s[col].sum(), f[col], col)
        equal(apply_map(s.raw, f.intercept, f.slope), s.calibrated, "Forecast mapping")
        equal([s.raw.mean(), s.recent2.mean(), s.calibrated.mean()],
              [f.raw_mean, f.recent_mean, f.calibrated_mean], "Forecast summary")
    v2 = panel.OUT.parent/"out_v2"/"08_backtest.csv"
    if v2.is_file():
        old = pd.read_csv(v2).query("model == 'volume'").sort_values("outcome_year")
        new = tables["backtests"].query("model == 'v2' and split == 'store_fold'").sort_values("outcome")
        cols = ["n", "events", "actual", "predicted", "AUC", "Brier", "top10pct_rate"]
        equal(old[cols], new[cols], "Reproduced V2 metrics")
        print("Reproduced four V2 volume-model results from the existing V2 output.")
    print("Verified 250,578 out-of-fold predictions, 70 calibration runs and two historical lists.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--published", action="store_true",
                        help="Check the public v3/ tables and documents without local data.")
    args = parser.parse_args()
    if args.published:
        panel.OUT = Path(__file__).resolve().parents[2]/"v3"
        panel.TABLES = panel.OUT/"tables"
        panel.CHARTS = panel.OUT/"charts"
    tables = {name: panel.read(name) for name in ROWS}
    verify_aggregates(tables)
    if not args.published:
        verify_private(tables)
    verify_reports()


if __name__ == "__main__":
    main()
