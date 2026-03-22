-- 建议方案：将原 4 张表拆成 7 张物理表，彻底隔离“合并 / 母公司”语义。
-- 下面示例假设你已经存在旧表：balance_sheet / income_sheet / cash_flow_sheet。

CREATE TABLE IF NOT EXISTS consolidated_balance_sheet LIKE balance_sheet;
CREATE TABLE IF NOT EXISTS parent_balance_sheet LIKE balance_sheet;

CREATE TABLE IF NOT EXISTS consolidated_income_sheet LIKE income_sheet;
CREATE TABLE IF NOT EXISTS parent_income_sheet LIKE income_sheet;

CREATE TABLE IF NOT EXISTS consolidated_cash_flow_sheet LIKE cash_flow_sheet;
CREATE TABLE IF NOT EXISTS parent_cash_flow_sheet LIKE cash_flow_sheet;

-- 如果你希望保留旧表，可不要删除；如果你希望强制新链路只写新表，可在确认后再做下列操作：
-- RENAME TABLE balance_sheet TO balance_sheet_legacy;
-- RENAME TABLE income_sheet TO income_sheet_legacy;
-- RENAME TABLE cash_flow_sheet TO cash_flow_sheet_legacy;
