# How do restaurants in dense areas compare?

**52,286 restaurants · Yelp academic dataset · Python · V2**

Among 51,318 restaurants with check-ins, the densest tenth had **4.92 times** the median monthly check-ins of the sparsest.
Yet **44.81%** were marked closed, compared with **23.69%** in the sparsest group.
These observations raise different questions about platform use, operating status and the cost of a location.

[English report](report-en.docx) · [中文完整报告](report-zh.docx) · [Data audit / 数据核验](01_profile.md) · [Analysis code](code/README.md)

![Monthly check-ins and closed shares in the same density groups](charts/fig23_density_tension.png)

## Read the analysis

| Part | English | 中文 |
|---|---|---|
| 1 | [Operating status and delivery](FINDINGS_EN.md) | [营业状态与外送](FINDINGS.md) |
| 2 | [Check-ins and density](FINDINGS_TRAFFIC_EN.md) | [打卡与商圈密度](FINDINGS_客流分析.md) |
| 3 | [Rent and modeled returns](FINDINGS_PROFIT_EN.md) | [盈利情景与租金](FINDINGS_盈利口径.md) |
| 4 | [Gaps in review activity](FINDINGS_HAZARD_EN.md) | [评论中断与年度回测](FINDINGS_HAZARD.md) |

## Which signals hold up?

- **Snapshot status.** The model with density and missingness indicators reached AUC **0.804** in held-out cities. Rating alone reached 0.506. Profile completeness may reflect listing age. Future closures require dated outcomes.
- **Check-in activity.** One standard deviation in rating was associated with **+19.77%** in fitted check-in intensity. Delivery had a small standardized association of **-1.71%**. Both are observational.
- **Rent scenarios.** Moving the dense-to-sparse rent ratio from 3 to 4 reduces the share of parameter combinations favoring the dense location from **54.73%** to **44.70%**. The dataset contains no actual profits.
- **Review gaps.** Rating change added no AUC gain in four annual tests. The activity model predicted 8.55% of stores would have no reviews in 2020. The observed share was 14.90%. A business can resume receiving reviews after a gap.

[Study design](charts/fig20_method_chain.png) · [City comparisons](charts/fig12_density_within_city.png) · [Annual calibration](charts/fig32_baseline_hazard.png)

## What changed in V2

本次逐表核对 14 个本地导出文件，保留外送信息未知的门店，修正高纬度邻店计数。营业状态按城市分组验证。
打卡和盈利情景使用同一组密度分界。季度分析只使用当时已有的评论信息，另以逐年留出、门店隔离的方式检验次年评论中断。
快照关闭、打卡强度、模拟收益和评论中断分别回答四个问题。

## Maps and scope

The sample includes 2,410 Alberta listings and selected US markets. Coverage is uneven.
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
