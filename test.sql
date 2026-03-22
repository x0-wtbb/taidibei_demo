USE financial_reports;

DROP TABLE IF EXISTS core_performance_indicators_sheet;
DROP TABLE IF EXISTS balance_sheet;
DROP TABLE IF EXISTS income_sheet;
DROP TABLE IF EXISTS cash_flow_sheet;

CREATE TABLE IF NOT EXISTS core_performance_indicators_sheet (
    stock_code VARCHAR(16) NOT NULL,
    stock_abbr VARCHAR(64) NOT NULL,
    company_name VARCHAR(128) NULL,
    exchange VARCHAR(8) NOT NULL,
    report_period VARCHAR(16) NOT NULL,
    report_date DATE NULL,
    report_type VARCHAR(16) NOT NULL,
    currency_unit VARCHAR(16) NOT NULL,
    is_valid TINYINT(1) NOT NULL DEFAULT 1,

    revenue DECIMAL(20,4) NULL,
    net_profit_parent DECIMAL(20,4) NULL,
    net_profit_deducted DECIMAL(20,4) NULL,
    net_cash_from_operating DECIMAL(20,4) NULL,
    basic_eps DECIMAL(20,4) NULL,
    diluted_eps DECIMAL(20,4) NULL,
    weighted_roe DECIMAL(10,4) NULL,
    total_assets DECIMAL(20,4) NULL,
    net_assets_parent DECIMAL(20,4) NULL,
    debt_ratio DECIMAL(10,4) NULL,
    gross_margin DECIMAL(10,4) NULL,
    net_margin DECIMAL(10,4) NULL,

    PRIMARY KEY (report_period, report_type, exchange, stock_abbr, stock_code)
);

CREATE TABLE IF NOT EXISTS balance_sheet (
    stock_code VARCHAR(16) NOT NULL,
    stock_abbr VARCHAR(64) NOT NULL,
    company_name VARCHAR(128) NULL,
    exchange VARCHAR(8) NOT NULL,
    report_period VARCHAR(16) NOT NULL,
    report_date DATE NULL,
    report_type VARCHAR(16) NOT NULL,
    currency_unit VARCHAR(16) NOT NULL,
    is_valid TINYINT(1) NOT NULL DEFAULT 1,

    cash_and_equivalents DECIMAL(20,4) NULL,
    trading_fin_assets DECIMAL(20,4) NULL,
    notes_receivable DECIMAL(20,4) NULL,
    accounts_receivable DECIMAL(20,4) NULL,
    prepayments DECIMAL(20,4) NULL,
    other_receivables DECIMAL(20,4) NULL,
    inventory DECIMAL(20,4) NULL,
    total_current_assets DECIMAL(20,4) NULL,
    long_term_equity_investment DECIMAL(20,4) NULL,
    fixed_assets DECIMAL(20,4) NULL,
    construction_in_progress DECIMAL(20,4) NULL,
    intangible_assets DECIMAL(20,4) NULL,
    goodwill DECIMAL(20,4) NULL,
    total_non_current_assets DECIMAL(20,4) NULL,
    total_assets DECIMAL(20,4) NULL,
    short_term_borrowings DECIMAL(20,4) NULL,
    notes_payable DECIMAL(20,4) NULL,
    accounts_payable DECIMAL(20,4) NULL,
    contract_liabilities DECIMAL(20,4) NULL,
    payroll_payable DECIMAL(20,4) NULL,
    tax_payable DECIMAL(20,4) NULL,
    other_payables DECIMAL(20,4) NULL,
    total_current_liabilities DECIMAL(20,4) NULL,
    long_term_borrowings DECIMAL(20,4) NULL,
    bonds_payable DECIMAL(20,4) NULL,
    deferred_tax_liabilities DECIMAL(20,4) NULL,
    total_non_current_liabilities DECIMAL(20,4) NULL,
    total_liabilities DECIMAL(20,4) NULL,
    paid_in_capital DECIMAL(20,4) NULL,
    capital_reserve DECIMAL(20,4) NULL,
    surplus_reserve DECIMAL(20,4) NULL,
    retained_earnings DECIMAL(20,4) NULL,
    total_equity DECIMAL(20,4) NULL,

    PRIMARY KEY (report_period, report_type, exchange, stock_abbr, stock_code)
);

CREATE TABLE IF NOT EXISTS income_sheet (
    stock_code VARCHAR(16) NOT NULL,
    stock_abbr VARCHAR(64) NOT NULL,
    company_name VARCHAR(128) NULL,
    exchange VARCHAR(8) NOT NULL,
    report_period VARCHAR(16) NOT NULL,
    report_date DATE NULL,
    report_type VARCHAR(16) NOT NULL,
    currency_unit VARCHAR(16) NOT NULL,
    is_valid TINYINT(1) NOT NULL DEFAULT 1,

    revenue DECIMAL(20,4) NULL,
    operating_cost DECIMAL(20,4) NULL,
    tax_and_surcharge DECIMAL(20,4) NULL,
    selling_expense DECIMAL(20,4) NULL,
    admin_expense DECIMAL(20,4) NULL,
    rd_expense DECIMAL(20,4) NULL,
    finance_expense DECIMAL(20,4) NULL,
    other_income DECIMAL(20,4) NULL,
    investment_income DECIMAL(20,4) NULL,
    fair_value_change_income DECIMAL(20,4) NULL,
    credit_impairment_loss DECIMAL(20,4) NULL,
    asset_impairment_loss DECIMAL(20,4) NULL,
    operating_profit DECIMAL(20,4) NULL,
    non_operating_income DECIMAL(20,4) NULL,
    non_operating_expense DECIMAL(20,4) NULL,
    total_profit DECIMAL(20,4) NULL,
    income_tax_expense DECIMAL(20,4) NULL,
    net_profit DECIMAL(20,4) NULL,
    net_profit_parent DECIMAL(20,4) NULL,
    minority_profit_loss DECIMAL(20,4) NULL,
    basic_eps DECIMAL(20,4) NULL,
    diluted_eps DECIMAL(20,4) NULL,

    PRIMARY KEY (report_period, report_type, exchange, stock_abbr, stock_code)
);

CREATE TABLE IF NOT EXISTS cash_flow_sheet (
    stock_code VARCHAR(16) NOT NULL,
    stock_abbr VARCHAR(64) NOT NULL,
    company_name VARCHAR(128) NULL,
    exchange VARCHAR(8) NOT NULL,
    report_period VARCHAR(16) NOT NULL,
    report_date DATE NULL,
    report_type VARCHAR(16) NOT NULL,
    currency_unit VARCHAR(16) NOT NULL,
    is_valid TINYINT(1) NOT NULL DEFAULT 1,

    cash_received_from_sales DECIMAL(20,4) NULL,
    tax_refund_received DECIMAL(20,4) NULL,
    other_cash_received_operating DECIMAL(20,4) NULL,
    operating_cash_inflow DECIMAL(20,4) NULL,
    cash_paid_for_goods_services DECIMAL(20,4) NULL,
    cash_paid_to_employees DECIMAL(20,4) NULL,
    taxes_paid DECIMAL(20,4) NULL,
    other_cash_paid_operating DECIMAL(20,4) NULL,
    operating_cash_outflow DECIMAL(20,4) NULL,
    net_cash_from_operating DECIMAL(20,4) NULL,
    cash_received_from_investment_recovery DECIMAL(20,4) NULL,
    cash_received_from_investment_income DECIMAL(20,4) NULL,
    investing_cash_inflow DECIMAL(20,4) NULL,
    cash_paid_for_long_term_assets DECIMAL(20,4) NULL,
    cash_paid_for_investments DECIMAL(20,4) NULL,
    investing_cash_outflow DECIMAL(20,4) NULL,
    net_cash_from_investing DECIMAL(20,4) NULL,
    cash_received_from_investors DECIMAL(20,4) NULL,
    cash_received_from_borrowings DECIMAL(20,4) NULL,
    financing_cash_inflow DECIMAL(20,4) NULL,
    cash_paid_for_debt_repayment DECIMAL(20,4) NULL,
    cash_paid_for_dividend_or_interest DECIMAL(20,4) NULL,
    financing_cash_outflow DECIMAL(20,4) NULL,
    net_cash_from_financing DECIMAL(20,4) NULL,
    net_increase_in_cash DECIMAL(20,4) NULL,
    beginning_cash_balance DECIMAL(20,4) NULL,
    ending_cash_balance DECIMAL(20,4) NULL,

    PRIMARY KEY (report_period, report_type, exchange, stock_abbr, stock_code)
);

SHOW TABLES;