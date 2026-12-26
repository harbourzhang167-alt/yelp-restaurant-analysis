# Data audit · 数据核验 · V2

**14 CSV files · 39,688,681 rows · 12,545,839,977 bytes**

Cleaned reviews span 2005-02-16 to 2022-01-19. The last complete quarter is 2021Q4.

The original project describes 17 upstream tables. This release checks the local export against its own manifest.
Rows include repeated representations of reviews and derived tables. Adding them measures input size only.

本次以本地导出清单为准，逐个 CSV 解析带引号和换行的记录，核对列名及顺序、字段数与行数。
上游项目记载的 17 张表与当前落地文件范围不同。各表可能重复描述同一批评论，不能将总行数解读为独立观测量。

| Local export / 本地表 | Fields / 列 | Manifest / 清单 | Parsed / 实读 | Width errors / 错列 |
|---|---:|---:|---:|---:|
| checkin_summary | 2 | 51,318 | 51,318 | 0 |
| business_checkin_summary | 12 | 51,318 | 51,318 | 0 |
| cleaned_restaurants | 26 | 52,286 | 52,286 | 0 |
| yelp_restaurants | 33 | 52,286 | 52,286 | 0 |
| restaurant_quarterly_trajectory | 8 | 986,088 | 986,088 | 0 |
| yelp_tips | 5 | 649,181 | 649,181 | 0 |
| yelp_users | 10 | 1,446,025 | 1,446,025 | 0 |
| cleaned_checkin_expanded | 2 | 8,515,582 | 8,515,582 | 0 |
| checkin_restaurant_hourly | 15 | 1,995,584 | 1,995,584 | 0 |
| final_performance_master | 7 | 4,724,683 | 4,724,683 | 0 |
| final_warning_data | 7 | 4,724,683 | 4,724,683 | 0 |
| cleaned_reviews | 9 | 4,724,683 | 4,724,683 | 0 |
| yelp_reviews | 9 | 4,724,684 | 4,724,684 | 0 |
| yelp_reviews_raw | 9 | 6,990,280 | 6,990,280 | 0 |

## Populations / 样本口径

- 52,286 unique restaurants, including 2,410 in Alberta. 17,282 marked closed. The status field has no closure date.
- 4,724,683 cleaned restaurant reviews, 649,181 tips and 8,515,582 check-in events. 1,446,025 profiles appear in the user table.
- 51,318 stores have a check-in. 968 have none and are excluded from intensity estimates.
- 49,763 stores have an eligible active quarter with complete follow-up. The annual tests use separate year-specific cohorts.
- 52,286 家门店中，17,282 家在快照中标记关闭。打卡分析排除无记录的 968 家。季度分析需满足历史评论量与后续观察期要求。
- 城市按州或省及规范化名称归组。邻店距离使用球面公式。对 207 个点逐一与全样本测距核对，覆盖 0.5、1 和 2 公里。坐标相同的不同门店保留。

[English](FINDINGS_EN.md) · [中文](FINDINGS.md)
