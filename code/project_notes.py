"""Publish the scope audit and bilingual navigation alongside both reports."""
from reports import meta, FILES, TITLES
from v2 import OUT, read

def note(name, body):
    (OUT/name).write_text(body.strip()+"\n", encoding="utf-8", newline="\n")


def make_notes():
    inv=read("01_inventory")
    dates=inv[inv.max_date.notna()].iloc[0]
    s=meta("03_scope")
    checks=meta("03_spatial_check")
    score=read("03_validation").query("fold == 'pooled'").set_index("model")
    gap=meta("08_scope")
    fit=meta("07_traffic_fit")
    co=read("07_traffic_coefs").set_index("feature")
    a,b=read("07_traffic_density").iloc[[0,-1]].to_dict("records")
    ratio=b["median_traffic_per_month"]/a["median_traffic_per_month"]
    rates=read("07_sensitivity_shares").set_index("k").share
    hours=read("08_backtest").query("model == 'volume'").set_index("outcome_year")
    rows="\n".join(f"| {r.table.split('.')[-1]} | {r.fields} | {r.listed_rows:,} | {r.read_rows:,} | {r.wrong_width} |"
                   for r in inv.itertuples())
    note("01_profile.md", f"""# Data audit · 数据核验 · V2

**{len(inv)} CSV files · {inv.read_rows.sum():,} rows · {inv.bytes.sum():,} bytes**

Cleaned reviews span {dates.min_date} to {dates.max_date}. The last complete quarter is {gap['end']}.

The original project describes 17 upstream tables. This release checks the local export against its own manifest.
Rows include repeated representations of reviews and derived tables. Adding them measures input size only.

本次以本地导出清单为准，逐个 CSV 解析带引号和换行的记录，核对列名及顺序、字段数与行数。
上游项目记载的 17 张表与当前落地文件范围不同。各表可能重复描述同一批评论，不能将总行数解读为独立观测量。

| Local export / 本地表 | Fields / 列 | Manifest / 清单 | Parsed / 实读 | Width errors / 错列 |
|---|---:|---:|---:|---:|
{rows}

## Populations / 样本口径

- {s['stores']:,} unique restaurants, including {s['ab']:,} in Alberta. {s['closed']:,} marked closed. The status field has no closure date.
- {s['n_reviews']:,} cleaned restaurant reviews, {s['tips']:,} tips and {s['checkins']:,} check-in events. {s['users']:,} profiles appear in the user table.
- {fit['n']:,} stores have a check-in. {s['stores']-fit['n']:,} have none and are excluded from intensity estimates.
- {gap['stores']:,} stores have an eligible active quarter with complete follow-up. The annual tests use separate year-specific cohorts.
- {s['stores']:,} 家门店中，{s['closed']:,} 家在快照中标记关闭。打卡分析排除无记录的 {s['stores']-fit['n']:,} 家。季度分析需满足历史评论量与后续观察期要求。
- 城市按州或省及规范化名称归组。邻店距离使用球面公式。对 {checks['full_distance_checks']} 个点逐一与全样本测距核对，覆盖 0.5、1 和 2 公里。坐标相同的不同门店保留。

[English](FINDINGS_EN.md) · [中文](FINDINGS.md)
""")
    nav="\n".join(f"| {i+1} | [{TITLES['en'][i]}]({FILES['en'][i]}) | [{TITLES['zh'][i]}]({FILES['zh'][i]}) |"
                  for i in range(4))
    note("README_showcase.md", f"""# How do restaurants in dense areas compare?

**{s['stores']:,} restaurants · Yelp academic dataset · Python · V2**

Among {fit['n']:,} restaurants with check-ins, the densest tenth had **{ratio:.2f} times** the median monthly check-ins of the sparsest.
Yet **{b['closure_rate']:.2%}** were marked closed, compared with **{a['closure_rate']:.2%}** in the sparsest group.
These observations raise different questions about platform use, operating status and the cost of a location.

[English report](report-en.docx) · [中文完整报告](report-zh.docx) · [Data audit / 数据核验](01_profile.md) · [Analysis code](code/README.md)

![Monthly check-ins and closed shares in the same density groups](charts/fig23_density_tension.png)

## Read the analysis

| Part | English | 中文 |
|---|---|---|
{nav}

## Which signals hold up?

- **Snapshot status.** The model with density and missingness indicators reached AUC **{score.loc['density_with_unknown','AUC']:.3f}** in held-out cities. Rating alone reached {score.loc['stars','AUC']:.3f}. Profile completeness may reflect listing age. Future closures require dated outcomes.
- **Check-in activity.** One standard deviation in rating was associated with **{co.loc['business_stars','pct_effect_per_SD']:+.2f}%** in fitted check-in intensity. Delivery had a small standardized association of **{co.loc['is_delivery','pct_effect_per_SD']:+.2f}%**. Both are observational.
- **Rent scenarios.** Moving the dense-to-sparse rent ratio from 3 to 4 reduces the share of parameter combinations favoring the dense location from **{rates.loc[3]:.2%}** to **{rates.loc[4]:.2%}**. The dataset contains no actual profits.
- **Review gaps.** Rating change added no AUC gain in four annual tests. The activity model predicted {hours.loc[2020,'predicted']:.2%} of stores would have no reviews in 2020. The observed share was {hours.loc[2020,'actual']:.2%}. A business can resume receiving reviews after a gap.

[Study design](charts/fig20_method_chain.png) · [City comparisons](charts/fig12_density_within_city.png) · [Annual calibration](charts/fig32_baseline_hazard.png)

## What changed in V2

本次逐表核对 {len(inv)} 个本地导出文件，保留外送信息未知的门店，修正高纬度邻店计数。营业状态按城市分组验证。
打卡和盈利情景使用同一组密度分界。季度分析只使用当时已有的评论信息，另以逐年留出、门店隔离的方式检验次年评论中断。
快照关闭、打卡强度、模拟收益和评论中断分别回答四个问题。

## Maps and scope

The sample includes {s['ab']:,} Alberta listings and selected US markets. Coverage is uneven.
State panels use recorded US state codes with multiple listings. Simplified outlines miss some coastal points. The neighborhood views show sample locations at different scales.
Nearby listings may have operated in different years.

[US coverage](charts/fig14_us_map_states_cities.png) · [Philadelphia block](charts/maps/philadelphia-block.jpg) · [Nashville district](charts/maps/nashville-district.jpg)

## Team and contribution

This was a four-person BDAO project at the University of Auckland. My contributions covered data preparation, analytical direction, visualization and communication. I used an AI-assisted Python and shell workflow for implementation and review.

## Data and checks

[Data access and limits](DATA.md) · [Reproduction guide](code/README.md) · [MIT license for code](LICENSE)

The showcase contains analysis code, summary figures and reports. Raw exports, store-level tables, tile caches and credentials stay private.
Map imagery © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/).

Run the link and credential checks from the repository root with `python scripts/check_links.py` and `python scripts/check_no_secrets.py`.
""")
    note("DATA.md", """# Data access · 数据来源

This project uses the [Yelp academic dataset](https://www.yelp.com/dataset) and a course-specific BigQuery export.
Obtain the dataset through Yelp under its applicable terms. Reproducing this export also requires authorized access to the course tables and their manifest.
The public JSON files alone do not recreate the course-specific cleaning and table definitions.

The [audit](01_profile.md) lists the local inputs. Names take the form `bdao_group4.<table>.csv`. The manifest lists each table, row count and column schema.
Only aggregate results, rendered figures and code are shared here. Individual listings, reviews and cached map inputs remain local.
Map imagery © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/).

原始数据请通过 Yelp 的授权渠道获取。复跑这套分析还需课程项目的清洗表和导出清单。展示仓库仅提供汇总、图表和代码，不含原始数据、逐店结果和地图缓存。
""")
    note("README_showcase_code.md", """# Reproduce V2

The code runs from `code/` in the showcase or `analysis/` in the working repository. Commands below use the showcase layout.
Use Python 3.12 with NumPy 2.3.5, pandas 3.0.1, Pillow 13.0.0 and python-docx 1.2.0 for the tested environment.
For bilingual charts install Microsoft YaHei or a compatible CJK font. The reference run used Windows.

## Without the private data

```bash
python -m pip install -r requirements.txt
python code/test_v2.py
python scripts/check_links.py
python scripts/check_no_secrets.py
```

## With the authorized export

Put the 14 course CSVs and `_manifest.json` under `data/bigquery/` at the repository root. See the [input audit](../01_profile.md) and [data notes](../DATA.md).
For maps, supply the original state polygons at `analysis/data/us-states.geojson` and the corresponding cached OpenStreetMap tiles under `analysis/data/tiles/`. Cached street vectors are optional. The standard pipeline runs offline.

```bash
python code/run_v2.py --skip-maps
python code/run_v2.py
python code/run_v2.py --reports-only
python code/validate_v2.py
```

The first command runs the statistical pipeline, core charts, both Word reports and all eight Markdown chapters without map inputs. The second is a complete alternative with maps. The third rebuilds the reports from existing outputs. The last checks a full build against the reference export. Use `--skip-maps` for validation or report rebuilding without maps.

Results go to `analysis/out_v2/`. Intermediate per-store files stay under `private/`. V1 under `analysis/out/` is only used for an optional spatial comparison.
Keep the original CSV encodings, column names and export manifest. A different export needs a fresh review of the reference counts, date window, charts and narrative before release.

| Stage | Calculation |
|---|---|
| 01, 02 | Parse the manifest and all CSVs, validate joins and rebuild store features |
| 03, 03b, 03c | Separate missing responses, count spherical neighbors and hold out whole cities |
| 11 | Fit standardized log monthly check-in intensity and bootstrap by store |
| 13, 15 | Reuse check-in bands, solve for equal returns with unequal spans and test 3,168 cases |
| 18, 19 | Construct first observed four-quarter review gaps and fit a store-clustered logistic model |
| 21 | Roll forward by outcome year and hold out stores to test full-year review gaps |
| 05–09 | Render maps from local inputs. Street download helpers 08c–08f are outside the standard run |
| 04, 04b, 10, 12, 14, 16, 20 | Regenerate charts from the same aggregate tables as the text |
| 17 | Produce editable Word files and Markdown using the shared report definitions |

Legacy figure filenames remain stable for links. Figure 30 now shows odds ratios, figure 31 shows annual holdout AUC and figure 32 compares predicted and observed rates.
""")
