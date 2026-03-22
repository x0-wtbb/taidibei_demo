import pymysql
import pandas as pd
from config import MYSQL_CONFIG

# 这里放比赛样例里已经遇到/高频会用到的公司，至少补齐华润三九
data = [
    {"stock_code": "600080", "stock_abbr": "金花股份", "company_name": "金花企业（集团）股份有限公司", "exchange": "SSE"},
    {"stock_code": "000001", "stock_abbr": "平安银行", "company_name": "平安银行股份有限公司", "exchange": "SZSE"},
    {"stock_code": "600519", "stock_abbr": "贵州茅台", "company_name": "贵州茅台酒股份有限公司", "exchange": "SSE"},
    {"stock_code": "000858", "stock_abbr": "五粮液", "company_name": "宜宾五粮液股份有限公司", "exchange": "SZSE"},
    {"stock_code": "000999", "stock_abbr": "华润三九", "company_name": "华润三九医药股份有限公司", "exchange": "SZSE"},
]

df = pd.DataFrame(data)
conn = pymysql.connect(host=MYSQL_CONFIG["host"], port=MYSQL_CONFIG["port"], user=MYSQL_CONFIG["user"], password=MYSQL_CONFIG["password"], database=MYSQL_CONFIG["database"], charset=MYSQL_CONFIG["charset"], autocommit=False)
try:
    with conn.cursor() as cursor:
        for _, row in df.iterrows():
            cursor.execute("""INSERT INTO company_info(stock_code, stock_abbr, company_name, exchange) VALUES (%s,%s,%s,%s) ON DUPLICATE KEY UPDATE stock_abbr=VALUES(stock_abbr), company_name=VALUES(company_name), exchange=VALUES(exchange)""", (row["stock_code"], row["stock_abbr"], row["company_name"], row["exchange"]))
    conn.commit()
    print("company_info 导入完成")
finally:
    conn.close()
