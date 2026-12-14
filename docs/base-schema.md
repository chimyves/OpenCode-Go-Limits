# 飞书多维表列结构 | Feishu Base column schema

启用 Base 同步（`base_token` + `table_id` + `lark_cli`）前，先按下面结构建表。字段名需与下表完全一致（monitor.py 按名写入）。

Before enabling Base sync, create a table with exactly these column names (monitor.py writes by name).

| 字段名 | 字段类型 | 来源字段 |
|--------|----------|----------|
| 模型 | 文本 (Text) | `model_id`，主键性质 |
| 名称 | 文本 (Text) | `name` |
| 类型 | 文本 (Text) | `type` |
| 系列 | 文本 (Text) | `family` |
| Go月额度(USD) | 数字 (Number) | `monthly_limit_go` |
| GoPlus月额度(USD) | 数字 (Number) | `monthly_limit_go_plus` |
| GoTeams月额度(USD) | 数字 (Number) | `api_monthly_go_teams` |
| Go估算请求/5h | 数字 (Number) | `est_requests_5h_go` |
| GoPlus估算请求/5h | 数字 (Number) | `est_requests_5h_go_plus` |
| 输入价$/1M | 数字 (Number) | `price_input_per_1m` |
| 输出价$/1M | 数字 (Number) | `price_output_per_1m` |
| 上下文 | 数字 (Number) | `context_limit` |
| 训练数据 | 复选框 (Checkbox) | `training` |
| ZDR | 复选框 (Checkbox) | `zdr` |
| 受限地区 | 复选框 (Checkbox) | `limited_regions` |
| 精选 | 复选框 (Checkbox) | `featured` |
| 状态 | 单选 (Single select)：正常 / 新增 / 变更 | 由 monitor 维护 |
| 抓取时间 | 文本 (Text) | 本次写入时间 |
