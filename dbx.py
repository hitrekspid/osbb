import os, re, sqlite3, decimal

MSSQL = os.environ.get("OSBB_MSSQL")
if MSSQL:
    import pyodbc
    INTEGRITY = pyodbc.IntegrityError
else:
    INTEGRITY = sqlite3.IntegrityError
SQLITE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "osbb.db")


def adapt(sql, mssql=bool(MSSQL)):
    """Переклад невеликих відмінностей діалектів SQLite -> T-SQL."""
    if not mssql:
        return sql
    sql = re.sub(r"\bAS INTEGER\b", "AS INT", sql)
    sql = re.sub(r"\bsubstr\(paid_at,1,7\)", "CONVERT(CHAR(7),paid_at,23)", sql)
    sql = re.sub(r"\s+LIMIT\s+(\d+)\s*$", r" OFFSET 0 ROWS FETCH NEXT \1 ROWS ONLY", sql.strip())
    return sql


class Result:
    def __init__(self, rows): self.rows = rows
    def fetchall(self): return self.rows


class Conn:
    def __init__(self):
        if MSSQL:
            self.c = pyodbc.connect(MSSQL)
        else:
            self.c = sqlite3.connect(SQLITE_PATH)
            self.c.row_factory = sqlite3.Row
            self.c.execute("PRAGMA foreign_keys=ON")

    def execute(self, sql, params=()):
        cur = self.c.cursor() if MSSQL else self.c
        cur = cur.execute(adapt(sql), tuple(params))
        if cur.description is None:
            return Result([])
        cols = [d[0] for d in cur.description]
        rows = []
        for r in cur.fetchall():
            row = dict(zip(cols, tuple(r)))
            for k, v in row.items():
                if isinstance(v, decimal.Decimal):
                    row[k] = float(v)
            rows.append(row)
        return Result(rows)

    def commit(self): self.c.commit()
    def rollback(self): self.c.rollback()
    def close(self): self.c.close()
