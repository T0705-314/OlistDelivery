# Olist 电商订单履约与低分评价分析

[在线切换评价时点、件数和评分阈值](https://t0705-314.github.io/OlistDelivery/)　·　[订单整合 SQL](sql/orders.sql)　·　[分层对照 SQL](sql/metrics.sql)　·　[分步 Notebook](analysis.ipynb)　·　[验证记录](https://github.com/T0705-314/OlistDelivery/actions)

**只看签收后的评价，会遗漏约七成已评价的逾期订单。** 在巴西电商平台 Olist 的 6,381 笔有评价的逾期订单中，4,473 笔的最后评价回复时间早于签收。平台复盘配送体验时，应该单列等待期间的反馈。

![逾期订单全部评价及签收后评价的低分率](docs/compare.svg)

## 三个值得核对的数字

| 分析范围 | 准时订单低分率 | 逾期订单低分率 | 相差 |
|---|---:|---:|---:|
| 全部已评价订单 | 8,289 / 89,443 = 9.27% | 3,983 / 6,381 = 62.42% | 53.15 个百分点 |
| 仅签收时及之后回复的评价 | 8,258 / 89,263 = 9.25% | 371 / 1,908 = 19.44% | 10.19 个百分点 |
| 全部评价，限制可比较分组并统一权重 | 9.34% | 62.61% | 53.27 个百分点 |

低分定义为 1 或 2 星。每笔订单保留回复时间最晚的一条评价。在报告里可以改为只看 1 星、单件或多件订单。顾客可能在等待时已经给出差评，切换时间会改变样本组成。表中第二行不能解释为签收让同一批顾客的评分上升。

## 如何排除数据处理带来的偏差

1. **避免多对多重复。** 从 99,441 笔订单出发。先按订单汇总商品，再用窗口函数筛选评价，最后联接收件州。直接连接商品与评价会产生 110,005 行，实际可用的已评价订单只有 95,824 笔。使用唯一索引保证最终一笔订单只占一行。
2. **把日期和时间分开。** 96,470 笔有效签收订单中，按时间戳比较会得到 7,826 笔逾期，其中 1,292 笔在承诺日当天送达。把承诺日视作整天后，逾期为 6,534 笔，占 6.77%。没有评价的订单也进入该分母。
3. **比较相近的订单。** 按收件州、购买季度、单件或多件分组，组内两类订单均有至少 5 笔评价才纳入。按每组逾期订单数给两边加相同权重，全样本保留 142 组，覆盖 6,173 / 6,381 笔逾期评价。商品质量、卖家服务和评价选择仍可能干扰比较。

**可以怎样验证运营建议？** 在承诺日结束后，把尚未签收的订单随机分为常规服务组和进度通知组。事先确定七日投诉率为主要指标，同时跟踪触达率、评价响应率和额外服务成本。当前分析只讨论历史关联，未实际实施这项实验。

## 分步运行

[analysis.ipynb](analysis.ipynb) 已附本地运行结果和参数练习。可以在 Kaggle 添加文末数据集后运行，也可以在本地先执行 `python source.py`，再用安装了 pandas 和 NumPy 的 Jupyter 打开。 笔记本使用 pandas 重新计算核心指标，便于与 SQL 结果交叉核对。

## 在本地复核

使用 Python 3.11+ 及自带的 SQLite 3.25+。只需查看结果时，可直接打开 `docs/index.html`。提交的结果表包含 [样本核对](results/audit.csv)、[延迟天数分组](results/bands.csv) 和 [12 组敏感性分析](results/summary.csv)。

~~~bash
python -m unittest discover -s tests -v
python analyze.py
python report.py
~~~

首次运行会从 [Kaggle 的 Olist 官方数据集 v2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) 下载四份所需的 CSV，并逐份校验 SHA-256。也可将 `olist_orders_dataset.csv`、`olist_order_items_dataset.csv`、`olist_customers_dataset.csv`、`olist_order_reviews_dataset.csv` 放到 `data/` 下离线运行。代码只选取分析字段，不导出评论文本、订单或顾客编号。

公开数据练习，使用 AI 辅助开发和测试。原始数据由 Olist 发布，题为 [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)。本项目对原表进行过滤、关联、汇总和分层计算，衍生数据表及图表遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
