"""Build an optional local relational BI model from the audited CSV exports."""
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'model'
KEYS = {
    'dim_feeder': ['feeder_id'],
    'dim_month': ['month'],
    'dim_tariff': ['tariff_category'],
    'field_notes': ['source_row'],
    'fact_energy_month': ['feeder_id', 'month'],
    'fact_billing_tariff_month': ['feeder_id', 'month', 'tariff_category'],
    'fact_outage': ['outage_id'],
    'fact_feeder_month': ['feeder_id', 'month'],
}

def build():
    schema = ['PRAGMA foreign_keys=ON;']
    db = MODEL / 'citylight.sqlite'
    if db.exists():
        db.unlink()
    with sqlite3.connect(db) as con:
        con.execute('PRAGMA foreign_keys=ON')
        for table, keys in KEYS.items():
            frame = pd.read_csv(ROOT / 'data' / 'processed' / f'{table}.csv')
            definitions = []
            for name, dtype in frame.dtypes.items():
                kind = 'INTEGER' if pd.api.types.is_integer_dtype(dtype) or pd.api.types.is_bool_dtype(dtype) else 'REAL' if pd.api.types.is_numeric_dtype(dtype) else 'TEXT'
                definitions.append(f'"{name}" {kind}')
            definitions.append('PRIMARY KEY (' + ','.join(f'"{key}"' for key in keys) + ')')
            if 'feeder_id' in frame and table != 'dim_feeder':
                definitions.append('FOREIGN KEY (feeder_id) REFERENCES dim_feeder(feeder_id)')
            if 'month' in frame and table != 'dim_month':
                definitions.append('FOREIGN KEY (month) REFERENCES dim_month(month)')
            if 'tariff_category' in frame and table != 'dim_tariff':
                definitions.append('FOREIGN KEY (tariff_category) REFERENCES dim_tariff(tariff_category)')
            ddl = f'CREATE TABLE {table} (' + ',\n'.join(definitions) + ');'
            con.execute(ddl)
            schema.append(ddl)
            frame.to_sql(table, con, if_exists='append', index=False)
        views = '''CREATE VIEW v_company_health AS
SELECT
 SUM(CASE WHEN valid_balance THEN supplied_kwh END) AS matched_supplied_kwh,
 SUM(CASE WHEN valid_balance THEN billed_kwh END) AS matched_billed_kwh,
 SUM(unbilled_kwh) AS unbilled_kwh,
 100.0*SUM(unbilled_kwh)/NULLIF(SUM(CASE WHEN valid_balance THEN supplied_kwh END),0) AS loss_pct,
 SUM(amount_billed_rs) AS issued_rs,
 SUM(amount_paid_rs) AS observed_paid_rs,
 100.0*SUM(amount_paid_rs)/NULLIF(SUM(matched_billed_rs),0) AS collection_pct,
 SUM(unpaid_rs) AS observed_payment_gap_rs,
 SUM(outage_hours) AS known_union_outage_hours,
 SUM(unknown_duration_count) AS unknown_duration_events
FROM fact_feeder_month;
CREATE VIEW v_region_health AS
SELECT d.region,
 COUNT(DISTINCT d.feeder_id) AS feeders,
 100.0*SUM(f.unbilled_kwh)/NULLIF(SUM(CASE WHEN f.valid_balance THEN f.supplied_kwh END),0) AS loss_pct,
 100.0*SUM(f.amount_paid_rs)/NULLIF(SUM(f.matched_billed_rs),0) AS collection_pct,
 SUM(f.outage_hours) AS known_union_outage_hours
FROM dim_feeder d JOIN fact_feeder_month f USING(feeder_id) GROUP BY d.region;'''
        con.executescript(views)
        schema.append(views)
        assert not con.execute('PRAGMA foreign_key_check').fetchall()
        assert con.execute('SELECT COUNT(*) FROM fact_feeder_month').fetchone()[0] == 480
    (MODEL / 'schema.sql').write_text('\n\n'.join(schema) + '\n')
    print(db)

if __name__ == '__main__':
    build()
