CREATE DATABASE IF NOT EXISTS financial_reports
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE financial_reports;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS report_validation_result;
DROP TABLE IF EXISTS report_parse_log;
DROP TABLE IF EXISTS parent_cash_flow_sheet;
DROP TABLE IF EXISTS consolidated_cash_flow_sheet;
DROP TABLE IF EXISTS parent_income_sheet;
DROP TABLE IF EXISTS consolidated_income_sheet;
DROP TABLE IF EXISTS parent_balance_sheet;
DROP TABLE IF EXISTS consolidated_balance_sheet;
DROP TABLE IF EXISTS core_performance_indicators_sheet;
DROP TABLE IF EXISTS company_info;

SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE company_info (
    id BIGINT NOT NULL AUTO_INCREMENT,
    stock_code VARCHAR(20) NOT NULL,
    stock_abbr VARCHAR(100) NOT NULL,
    company_name VARCHAR(200) DEFAULT NULL,
    exchange VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_company_code (stock_code),
    KEY idx_company_abbr (stock_abbr)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='上市公司基础信息表';

CREATE TABLE core_performance_indicators_sheet (
    id BIGINT NOT NULL AUTO_INCREMENT,
    stock_code VARCHAR(20) NOT NULL,
    stock_abbr VARCHAR(100) NOT NULL,
    company_name VARCHAR(200) DEFAULT NULL,
    exchange VARCHAR(20) NOT NULL,
    report_period VARCHAR(50) NOT NULL,
    report_date VARCHAR(20) DEFAULT NULL,
    report_type VARCHAR(50) NOT NULL,
    currency_unit VARCHAR(20) DEFAULT '万元',
    is_valid TINYINT NOT NULL DEFAULT 1,
    revenue DECIMAL(20,4) DEFAULT NULL,
    net_profit_parent DECIMAL(20,4) DEFAULT NULL,
    net_profit_deducted DECIMAL(20,4) DEFAULT NULL,
    net_cash_from_operating DECIMAL(20,4) DEFAULT NULL,
    basic_eps DECIMAL(20,4) DEFAULT NULL,
    diluted_eps DECIMAL(20,4) DEFAULT NULL,
    weighted_roe DECIMAL(20,4) DEFAULT NULL,
    total_assets DECIMAL(20,4) DEFAULT NULL,
    net_assets_parent DECIMAL(20,4) DEFAULT NULL,
    debt_ratio DECIMAL(20,4) DEFAULT NULL,
    gross_margin DECIMAL(20,4) DEFAULT NULL,
    net_margin DECIMAL(20,4) DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_core_perf (stock_code, report_period, report_type, exchange, stock_abbr),
    KEY idx_core_perf_period (report_period),
    KEY idx_core_perf_company (stock_code, stock_abbr)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='主要财务指标表';

CREATE TABLE consolidated_balance_sheet (
    id BIGINT NOT NULL AUTO_INCREMENT,
    stock_code VARCHAR(20) NOT NULL,
    stock_abbr VARCHAR(100) NOT NULL,
    company_name VARCHAR(200) DEFAULT NULL,
    exchange VARCHAR(20) NOT NULL,
    report_period VARCHAR(50) NOT NULL,
    report_date VARCHAR(20) DEFAULT NULL,
    report_type VARCHAR(50) NOT NULL,
    currency_unit VARCHAR(20) DEFAULT '万元',
    is_valid TINYINT NOT NULL DEFAULT 1,
    cash_and_equivalents DECIMAL(20,4) DEFAULT NULL,
    trading_fin_assets DECIMAL(20,4) DEFAULT NULL,
    notes_receivable DECIMAL(20,4) DEFAULT NULL,
    accounts_receivable DECIMAL(20,4) DEFAULT NULL,
    prepayments DECIMAL(20,4) DEFAULT NULL,
    other_receivables DECIMAL(20,4) DEFAULT NULL,
    inventory DECIMAL(20,4) DEFAULT NULL,
    total_current_assets DECIMAL(20,4) DEFAULT NULL,
    long_term_equity_investment DECIMAL(20,4) DEFAULT NULL,
    fixed_assets DECIMAL(20,4) DEFAULT NULL,
    construction_in_progress DECIMAL(20,4) DEFAULT NULL,
    intangible_assets DECIMAL(20,4) DEFAULT NULL,
    goodwill DECIMAL(20,4) DEFAULT NULL,
    total_non_current_assets DECIMAL(20,4) DEFAULT NULL,
    total_assets DECIMAL(20,4) DEFAULT NULL,
    short_term_borrowings DECIMAL(20,4) DEFAULT NULL,
    notes_payable DECIMAL(20,4) DEFAULT NULL,
    accounts_payable DECIMAL(20,4) DEFAULT NULL,
    contract_liabilities DECIMAL(20,4) DEFAULT NULL,
    payroll_payable DECIMAL(20,4) DEFAULT NULL,
    tax_payable DECIMAL(20,4) DEFAULT NULL,
    other_payables DECIMAL(20,4) DEFAULT NULL,
    total_current_liabilities DECIMAL(20,4) DEFAULT NULL,
    long_term_borrowings DECIMAL(20,4) DEFAULT NULL,
    bonds_payable DECIMAL(20,4) DEFAULT NULL,
    deferred_tax_liabilities DECIMAL(20,4) DEFAULT NULL,
    total_non_current_liabilities DECIMAL(20,4) DEFAULT NULL,
    total_liabilities DECIMAL(20,4) DEFAULT NULL,
    paid_in_capital DECIMAL(20,4) DEFAULT NULL,
    capital_reserve DECIMAL(20,4) DEFAULT NULL,
    surplus_reserve DECIMAL(20,4) DEFAULT NULL,
    retained_earnings DECIMAL(20,4) DEFAULT NULL,
    total_equity DECIMAL(20,4) DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_cons_bs (stock_code, report_period, report_type, exchange, stock_abbr),
    KEY idx_cons_bs_period (report_period),
    KEY idx_cons_bs_company (stock_code, stock_abbr)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='合并资产负债表';

CREATE TABLE parent_balance_sheet LIKE consolidated_balance_sheet;
ALTER TABLE parent_balance_sheet COMMENT='母公司资产负债表';

CREATE TABLE consolidated_income_sheet (
    id BIGINT NOT NULL AUTO_INCREMENT,
    stock_code VARCHAR(20) NOT NULL,
    stock_abbr VARCHAR(100) NOT NULL,
    company_name VARCHAR(200) DEFAULT NULL,
    exchange VARCHAR(20) NOT NULL,
    report_period VARCHAR(50) NOT NULL,
    report_date VARCHAR(20) DEFAULT NULL,
    report_type VARCHAR(50) NOT NULL,
    currency_unit VARCHAR(20) DEFAULT '万元',
    is_valid TINYINT NOT NULL DEFAULT 1,
    revenue DECIMAL(20,4) DEFAULT NULL,
    operating_cost DECIMAL(20,4) DEFAULT NULL,
    tax_and_surcharge DECIMAL(20,4) DEFAULT NULL,
    selling_expense DECIMAL(20,4) DEFAULT NULL,
    admin_expense DECIMAL(20,4) DEFAULT NULL,
    rd_expense DECIMAL(20,4) DEFAULT NULL,
    finance_expense DECIMAL(20,4) DEFAULT NULL,
    other_income DECIMAL(20,4) DEFAULT NULL,
    investment_income DECIMAL(20,4) DEFAULT NULL,
    fair_value_change_income DECIMAL(20,4) DEFAULT NULL,
    credit_impairment_loss DECIMAL(20,4) DEFAULT NULL,
    asset_impairment_loss DECIMAL(20,4) DEFAULT NULL,
    operating_profit DECIMAL(20,4) DEFAULT NULL,
    non_operating_income DECIMAL(20,4) DEFAULT NULL,
    non_operating_expense DECIMAL(20,4) DEFAULT NULL,
    total_profit DECIMAL(20,4) DEFAULT NULL,
    income_tax_expense DECIMAL(20,4) DEFAULT NULL,
    net_profit DECIMAL(20,4) DEFAULT NULL,
    net_profit_parent DECIMAL(20,4) DEFAULT NULL,
    minority_profit_loss DECIMAL(20,4) DEFAULT NULL,
    basic_eps DECIMAL(20,4) DEFAULT NULL,
    diluted_eps DECIMAL(20,4) DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_cons_is (stock_code, report_period, report_type, exchange, stock_abbr),
    KEY idx_cons_is_period (report_period),
    KEY idx_cons_is_company (stock_code, stock_abbr)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='合并利润表';

CREATE TABLE parent_income_sheet LIKE consolidated_income_sheet;
ALTER TABLE parent_income_sheet COMMENT='母公司利润表';

CREATE TABLE consolidated_cash_flow_sheet (
    id BIGINT NOT NULL AUTO_INCREMENT,
    stock_code VARCHAR(20) NOT NULL,
    stock_abbr VARCHAR(100) NOT NULL,
    company_name VARCHAR(200) DEFAULT NULL,
    exchange VARCHAR(20) NOT NULL,
    report_period VARCHAR(50) NOT NULL,
    report_date VARCHAR(20) DEFAULT NULL,
    report_type VARCHAR(50) NOT NULL,
    currency_unit VARCHAR(20) DEFAULT '万元',
    is_valid TINYINT NOT NULL DEFAULT 1,
    cash_received_from_sales DECIMAL(20,4) DEFAULT NULL,
    tax_refund_received DECIMAL(20,4) DEFAULT NULL,
    other_cash_received_operating DECIMAL(20,4) DEFAULT NULL,
    operating_cash_inflow DECIMAL(20,4) DEFAULT NULL,
    cash_paid_for_goods_services DECIMAL(20,4) DEFAULT NULL,
    cash_paid_to_employees DECIMAL(20,4) DEFAULT NULL,
    taxes_paid DECIMAL(20,4) DEFAULT NULL,
    other_cash_paid_operating DECIMAL(20,4) DEFAULT NULL,
    operating_cash_outflow DECIMAL(20,4) DEFAULT NULL,
    net_cash_from_operating DECIMAL(20,4) DEFAULT NULL,
    cash_received_from_investment_recovery DECIMAL(20,4) DEFAULT NULL,
    cash_received_from_investment_income DECIMAL(20,4) DEFAULT NULL,
    investing_cash_inflow DECIMAL(20,4) DEFAULT NULL,
    cash_paid_for_long_term_assets DECIMAL(20,4) DEFAULT NULL,
    cash_paid_for_investments DECIMAL(20,4) DEFAULT NULL,
    investing_cash_outflow DECIMAL(20,4) DEFAULT NULL,
    net_cash_from_investing DECIMAL(20,4) DEFAULT NULL,
    cash_received_from_investors DECIMAL(20,4) DEFAULT NULL,
    cash_received_from_borrowings DECIMAL(20,4) DEFAULT NULL,
    financing_cash_inflow DECIMAL(20,4) DEFAULT NULL,
    cash_paid_for_debt_repayment DECIMAL(20,4) DEFAULT NULL,
    cash_paid_for_dividend_or_interest DECIMAL(20,4) DEFAULT NULL,
    financing_cash_outflow DECIMAL(20,4) DEFAULT NULL,
    net_cash_from_financing DECIMAL(20,4) DEFAULT NULL,
    net_increase_in_cash DECIMAL(20,4) DEFAULT NULL,
    beginning_cash_balance DECIMAL(20,4) DEFAULT NULL,
    ending_cash_balance DECIMAL(20,4) DEFAULT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_cons_cf (stock_code, report_period, report_type, exchange, stock_abbr),
    KEY idx_cons_cf_period (report_period),
    KEY idx_cons_cf_company (stock_code, stock_abbr)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='合并现金流量表';

CREATE TABLE parent_cash_flow_sheet LIKE consolidated_cash_flow_sheet;
ALTER TABLE parent_cash_flow_sheet COMMENT='母公司现金流量表';

CREATE TABLE report_parse_log (
    id BIGINT NOT NULL AUTO_INCREMENT,
    file_name VARCHAR(255) DEFAULT NULL,
    file_path VARCHAR(500) DEFAULT NULL,
    exchange VARCHAR(20) DEFAULT NULL,
    stock_code VARCHAR(20) DEFAULT NULL,
    stock_abbr VARCHAR(100) DEFAULT NULL,
    company_name VARCHAR(200) DEFAULT NULL,
    report_period VARCHAR(50) DEFAULT NULL,
    report_type VARCHAR(50) DEFAULT NULL,
    parse_status VARCHAR(20) NOT NULL,
    parse_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_parse_log_code_period (stock_code, report_period),
    KEY idx_parse_log_status (parse_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='PDF解析日志表';

CREATE TABLE report_validation_result (
    id BIGINT NOT NULL AUTO_INCREMENT,
    stock_code VARCHAR(20) DEFAULT NULL,
    stock_abbr VARCHAR(100) DEFAULT NULL,
    report_period VARCHAR(50) DEFAULT NULL,
    report_type VARCHAR(50) DEFAULT NULL,
    table_name VARCHAR(100) NOT NULL,
    is_passed TINYINT NOT NULL,
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_validation_code_period (stock_code, report_period),
    KEY idx_validation_table (table_name),
    KEY idx_validation_passed (is_passed)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据校验结果表';
