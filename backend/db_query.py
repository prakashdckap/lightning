#!/usr/bin/env python3
"""Query lighting.db with Python (no sqlite3 CLI needed). Usage: python3 db_query.py [table]"""
import sqlite3
import sys
import json

DB = "lighting.db"

def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    table = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lower()
    if table and table not in tables:
        print(f"Unknown table. Available: {tables}")
        conn.close()
        return
    if not table:
        print("Tables:", ", ".join(tables))
        for t in tables:
            cur.execute(f'SELECT COUNT(*) FROM "{t}"')
            print(f"  {t}: {cur.fetchone()[0]} rows")
        print("\nUsage: python3 db_query.py <table>   e.g.  python3 db_query.py analysis_jobs")
        conn.close()
        return
    cur.execute(f'SELECT * FROM "{table}" LIMIT 20')
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    print(f"--- {table} (up to 20 rows) ---")
    print("Columns:", ", ".join(cols))
    for r in rows:
        d = dict(zip(cols, r))
        for k in list(d.keys()):
            if isinstance(d[k], str) and len(d[k]) > 80:
                d[k] = d[k][:77] + "..."
        print(d)
    conn.close()

if __name__ == "__main__":
    main()
