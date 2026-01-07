# db.py
import sqlite3
import os
import json
import math
from collections import Counter
import pandas as pd
import numpy as np

DB_NAME = r"D:\project\data.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def execute_query(query, args=(), fetch=True):
    conn = get_connection()
    try:
        cursor = conn.execute(query, args)
        if fetch:
            return [dict(row) for row in cursor.fetchall()]
        else:
            conn.commit()
            return {"status": "success", "rows_affected": cursor.rowcount}
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()

def fetch_data(query, **kwargs):
    return execute_query(query)

def insert_data(query, **kwargs):
    return execute_query(query, fetch=False)

def get_all_tables(**kwargs):
    return execute_query("SELECT name FROM sqlite_master WHERE type='table';")

def get_table_schema(table, **kwargs):
    d = execute_query(f"PRAGMA table_info({table})")
    return [f"{r['name']} ({r['type']})" for r in d]

def get_column_names(table, **kwargs):
    d = execute_query(f"PRAGMA table_info({table})")
    return [r['name'] for r in d]

def get_row_by_id(table, row_id, **kwargs):
    return execute_query(f"SELECT * FROM {table} WHERE rowid = ?", (row_id,))

def get_data_with_limit(table, limit=10, **kwargs):
    return execute_query(f"SELECT * FROM {table} LIMIT ?", (limit,))

def get_data_with_offset(table, limit=10, offset=0, **kwargs):
    return execute_query(f"SELECT * FROM {table} LIMIT ? OFFSET ?", (limit, offset))

def get_recent_rows(table, limit=5, **kwargs):
    cols = get_column_names(table)
    dc = next((c for c in cols if 'date' in c.lower() or 'time' in c.lower()), None)
    if dc:
        q = f'SELECT * FROM "{table}" ORDER BY "{dc}" DESC LIMIT ?'
    else:
        q = f'SELECT * FROM "{table}" ORDER BY rowid DESC LIMIT ?'
    return execute_query(q, (limit,))

def get_rows_by_condition(table, condition, **kwargs):
    allowed = ["=", "<", ">", "<=", ">=", "!=", "LIKE"]
    if any(op in condition for op in allowed):
        q = f"SELECT * FROM {table} WHERE {condition} LIMIT 100"
        return execute_query(q)
    return {"error": "Invalid condition"}

def count_rows(table, **kwargs):
    r = execute_query(f"SELECT COUNT(*) as count FROM {table}")
    return r[0]['count'] if isinstance(r, list) and r else 0

def get_distinct_values(table, column, **kwargs):
    return execute_query(f"SELECT DISTINCT {column} FROM {table} LIMIT 50")

def get_min_max(table, column, **kwargs):
    r = execute_query(f"SELECT MIN({column}) as min_val, MAX({column}) as max_val FROM {table}")
    return r[0] if isinstance(r, list) and r else {"error": "failed"}

def get_average(table, column, **kwargs):
    r = execute_query(f"SELECT AVG({column}) as avg_val FROM {table}")
    return r[0]['avg_val'] if isinstance(r, list) and r else None

def get_sum(table, column, **kwargs):
    r = execute_query(f"SELECT SUM({column}) as sum_val FROM {table}")
    return r[0]['sum_val'] if isinstance(r, list) and r else None

def get_median(table, column, **kwargs):
    d = execute_query(f"SELECT {column} FROM {table} WHERE {column} IS NOT NULL ORDER BY {column}")
    v = [r[column] for r in d] if isinstance(d, list) else []
    if not v:
        return None
    import statistics
    return statistics.median(v)

def get_mode(table, column, **kwargs):
    d = execute_query(f"SELECT {column} FROM {table} WHERE {column} IS NOT NULL")
    v = [r[column] for r in d] if isinstance(d, list) else []
    if not v:
        return None
    c = Counter(v)
    return c.most_common(1)[0][0]

def get_standard_deviation(table, column, **kwargs):
    d = execute_query(f"SELECT {column} FROM {table}")
    v = [r[column] for r in d if r[column] is not None]
    if len(v) < 2:
        return 0
    import statistics
    return statistics.stdev(v)

def get_variance(table, column, **kwargs):
    d = execute_query(f"SELECT {column} FROM {table}")
    v = [r[column] for r in d if r[column] is not None]
    if len(v) < 2:
        return 0
    import statistics
    return statistics.variance(v)

def get_correlation(table, col1, col2, **kwargs):
    d = execute_query(f"SELECT {col1}, {col2} FROM {table}")
    if not isinstance(d, list) or not d:
        return 0
    df = pd.DataFrame(d)
    df[col1] = pd.to_numeric(df[col1], errors='coerce')
    df[col2] = pd.to_numeric(df[col2], errors='coerce')
    return df[col1].corr(df[col2])

def get_percentiles(table, column, **kwargs):
    d = execute_query(f"SELECT {column} FROM {table}")
    v = [r[column] for r in d if r[column] is not None]
    if not v:
        return {}
    arr = np.array(v)
    return {
        "p25": np.percentile(arr, 25),
        "p50": np.percentile(arr, 50),
        "p75": np.percentile(arr, 75),
        "p90": np.percentile(arr, 90),
    }

def get_pivot_data(table, row_col, val_col, agg_func='sum', **kwargs):
    q = f"SELECT {row_col}, {agg_func}({val_col}) as value FROM {table} GROUP BY {row_col}"
    return execute_query(q)

def check_data_quality(table, **kwargs):
    cols = get_column_names(table)
    r = {}
    for c in cols:
        x = execute_query(f"SELECT COUNT(*) as c FROM {table} WHERE {c} IS NULL")
        r[c] = {"null_count": x[0]['c'] if isinstance(x, list) else None}
    return r

def get_windowed_stats(table, column, **kwargs):
    q = f"""
    SELECT {column},
           AVG({column}) OVER (ORDER BY rowid ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS moving_avg
    FROM {table}
    LIMIT 100
    """
    return execute_query(q)

def get_primary_key(table, **kwargs):
    d = execute_query(f"PRAGMA table_info({table})")
    pk = [r['name'] for r in d if r['pk'] > 0] if isinstance(d, list) else []
    return pk[0] if pk else None

def get_foreign_keys(table, **kwargs):
    return execute_query(f"PRAGMA foreign_key_list({table})")

def get_indexes(table, **kwargs):
    return execute_query(f"PRAGMA index_list({table})")

def get_table_info(table, **kwargs):
    return {
        "schema": get_table_schema(table),
        "pk": get_primary_key(table),
        "count": count_rows(table)
    }

def get_database_size(**kwargs):
    pc = execute_query("PRAGMA page_count")
    ps = execute_query("PRAGMA page_size")
    if isinstance(pc, list) and isinstance(ps, list):
        return pc[0]['page_count'] * ps[0]['page_size']
    return None

def get_data_summary(table, **kwargs):
    return {
        "table": table,
        "row_count": count_rows(table),
        "columns": get_column_names(table)
    }

def vacuum_database(**kwargs):
    c = get_connection()
    c.execute("VACUUM")
    c.close()
    return {"message": "Database vacuumed."}

def backup_database(backup_path="backup.db", **kwargs):
    import shutil
    try:
        shutil.copy(DB_NAME, backup_path)
        return {"message": f"Backup created at {backup_path}"}
    except Exception as e:
        return {"error": str(e)}
