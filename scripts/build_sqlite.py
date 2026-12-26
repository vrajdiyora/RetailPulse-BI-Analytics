"""Load the retail CSV files into SQLite. Recreates data/retailpulse.db or specified file."""
from pathlib import Path
import csv,sqlite3,argparse
ROOT=Path(__file__).resolve().parents[1]
def load(target):
    target=Path(target) if target!=':memory:' else target
    if target!=':memory:' and target.exists():target.unlink()
    db=sqlite3.connect(target)
    db.executescript((ROOT/'sql/schema.sql').read_text())
    for table in ['dim_store','dim_product','dim_date','fact_sales']:
        with open(ROOT/'data'/f'{table}.csv',newline='',encoding='utf-8') as f:
            r=csv.reader(f);cols=next(r)
            db.executemany(f'INSERT INTO {table} ({",".join(cols)}) VALUES ({",".join("?" for _ in cols)})',r)
    db.commit()
    return db
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default=str(ROOT/'data/retailpulse.db'));args=p.parse_args()
    db=load(args.output);print('Loaded',db.execute('SELECT COUNT(*) FROM fact_sales').fetchone()[0],'fact rows; foreign key violations:',db.execute('PRAGMA foreign_key_check').fetchall());db.close()
