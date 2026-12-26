# Data access · 数据来源

This project uses the [Yelp academic dataset](https://www.yelp.com/dataset) and a course-specific BigQuery export.
Obtain the dataset through Yelp under its applicable terms. Reproducing this export also requires authorized access to the course tables and their manifest.
The public JSON files alone do not recreate the course-specific cleaning and table definitions.

The [audit](01_profile.md) lists the local inputs. Names take the form `bdao_group4.<table>.csv`. The manifest lists each table, row count and column schema.
Only aggregate results, rendered figures and code are shared here. Individual listings, reviews and cached map inputs remain local.
Map imagery © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/).

原始数据请通过 Yelp 的授权渠道获取。复跑这套分析还需课程项目的清洗表和导出清单。展示仓库仅提供汇总、图表和代码，不含原始数据、逐店结果和地图缓存。
