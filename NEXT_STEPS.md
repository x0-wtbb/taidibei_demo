# 下一步怎么做

1. 执行 `schema.sql` 建库建表。
2. 把本目录下的 `config.py`、`field_mapping.py`、`db.py`、`pdf_parser.py`、`validator.py`、`pipeline.py` 覆盖到你的项目根目录。
3. 确认你的 MySQL 连接信息已经写到环境变量，至少包括：
   - MYSQL_HOST
   - MYSQL_PORT
   - MYSQL_USER
   - MYSQL_PASSWORD
   - MYSQL_DATABASE
4. 先跑 3~5 份同时包含“合并报表 + 母公司报表”的 PDF 做冒烟测试。
5. 重点核查这几张表：
   - consolidated_balance_sheet
   - parent_balance_sheet
   - consolidated_income_sheet
   - parent_income_sheet
   - consolidated_cash_flow_sheet
   - parent_cash_flow_sheet
6. 校验成功后，再批量跑目录：`python pipeline.py`。
7. 跑完后抽查数据库：
   - 合并表和母公司表是否都各有数据
   - 是否仍出现合并/母公司完全相同
   - `report_parse_log` 和 `report_validation_result` 是否正常写入

## 第一批建议人工抽查的字段

- 资产负债表：`total_assets`, `total_liabilities`, `total_equity`
- 利润表：`revenue`, `total_profit`, `net_profit`, `net_profit_parent`
- 现金流量表：`net_cash_from_operating`, `net_increase_in_cash`, `beginning_cash_balance`, `ending_cash_balance`
- 核心指标表：`revenue`, `net_profit_parent`, `total_assets`, `net_cash_from_operating`

## 发现问题时先看哪里

- 表识别错：看 `pdf_parser.py` 里的 `page_matches_scope()` 和 `locate_candidate_pages()`
- 字段漏抽：看 `field_mapping.py` 是否缺别名
- 入库覆盖：看 `db.py` 写入的是不是 7 张表
- 校验误报：看 `validator.py` 里的容差 `_close()`
