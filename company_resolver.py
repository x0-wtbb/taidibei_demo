import pymysql
import re
from config import MYSQL_CONFIG

def get_conn():
    return pymysql.connect(host=MYSQL_CONFIG["host"], port=MYSQL_CONFIG["port"], user=MYSQL_CONFIG["user"], password=MYSQL_CONFIG["password"], database=MYSQL_CONFIG["database"], charset=MYSQL_CONFIG["charset"], autocommit=False, cursorclass=pymysql.cursors.DictCursor)

def _norm_name(s: str) -> str:
    if not s:
        return ""
    s = s.strip()
    s = re.sub(r"[\s:：()（）·•\-]+", "", s)
    return s

def enrich_meta_with_company(meta):
    conn = get_conn()
    try:
        with conn.cursor() as cursor:
            if meta.stock_code:
                cursor.execute("""SELECT stock_code, stock_abbr, company_name, exchange FROM company_info WHERE stock_code=%s LIMIT 1""", (meta.stock_code,))
                row = cursor.fetchone()
                if row:
                    meta.stock_abbr = row["stock_abbr"]
                    meta.company_name = row["company_name"]
                    meta.exchange = row["exchange"]
                    return meta

            if meta.stock_abbr:
                cursor.execute("""SELECT stock_code, stock_abbr, company_name, exchange FROM company_info WHERE stock_abbr=%s LIMIT 1""", (meta.stock_abbr,))
                row = cursor.fetchone()
                if row:
                    meta.stock_code = row["stock_code"]
                    meta.company_name = row["company_name"]
                    meta.exchange = row["exchange"]
                    return meta

                # 模糊兜底：去空格和标点后比较
                norm = _norm_name(meta.stock_abbr)
                cursor.execute("SELECT stock_code, stock_abbr, company_name, exchange FROM company_info")
                rows = cursor.fetchall()
                for row in rows:
                    if _norm_name(row["stock_abbr"]) == norm:
                        meta.stock_code = row["stock_code"]
                        meta.stock_abbr = row["stock_abbr"]
                        meta.company_name = row["company_name"]
                        meta.exchange = row["exchange"]
                        return meta
        return meta
    finally:
        conn.close()
