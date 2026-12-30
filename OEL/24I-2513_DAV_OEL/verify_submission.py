"""Independent cross-artifact acceptance checks for the CityLight submission."""
from pathlib import Path
import hashlib
import json
import math
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent
COSTS = {'cabling': 12, 'transformer': 15, 'smart': 8, 'community': 3}

def close(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-5),(a,b)

def verify():
    d=json.loads((ROOT/'output/dashboard.json').read_text())
    for name,digest in json.loads((ROOT/'output/source_manifest.json').read_text()).items():
        assert hashlib.sha256(((ROOT/name) if name.startswith('reference/') else (ROOT/'data/raw'/name)).read_bytes()).hexdigest()==digest
    feeders=d['feeders']; ids={f['id'] for f in feeders}
    assert len(feeders)==len(ids)==40
    assert len(d['regions'])==4 and d['meta']['synthetic'] is True
    assert all(len(f['months'])==12 for f in feeders)
    monthly=pd.read_csv(ROOT/'data/processed/fact_feeder_month.csv')
    assert len(monthly)==480 and not monthly.duplicated(['feeder_id','month']).any()
    assert set(monthly.feeder_id)==ids
    for region in d['regions']:
        selected=[f for f in feeders if f['region']==region['name']]
        close(region['loss_pct'],100*sum(f['unbilled_kwh'] for f in selected)/sum(f['supplied_kwh'] for f in selected))
    for name,plan in d['plans'].items():
        assert plan['cost_m']<=d['meta']['budget_m']==70
        assert len({s['feeder_id'] for s in plan['selections']})==len(plan['selections'])
        close(plan['cost_m'],sum(COSTS[o] for s in plan['selections'] for o in s['options']))
        for s in plan['selections']:
            assert s['feeder_id'] in ids
            assert not {'smart','community'}.issubset(s['options'])
            close(s['cost_m'],sum(COSTS[o] for o in s['options']))
        assert len({s['region'] for s in plan['selections']})==4
        for scenario in ('low','base','high'):
            for measure in ('cash_rs','energy_kwh','outage_hours','customer_outage_hours'):
                close(plan['benefits'][scenario][measure],sum(s['benefits'][scenario][measure] for s in plan['selections']))
            cash=plan['benefits'][scenario]['cash_rs']
            if cash>0:close(plan['benefits'][scenario]['payback_years'],plan['cost_m']*1e6/cash)
        for metric in ('cash_rs','energy_kwh','outage_hours'):
            assert plan['benefits']['low'][metric]<=plan['benefits']['base'][metric]<=plan['benefits']['high'][metric]
    original=json.loads((ROOT/'history/original_dashboard.json').read_text())
    previous={f['id']:f for f in original['feeders']}
    corrected_rows=0
    for feeder in feeders:
        before_months={m['month']:m for m in previous[feeder['id']]['months']}
        for month in feeder['months']:
            before=before_months[month['month']]
            affected=feeder['region']=='Rural' and '2025-09'<=month['month']<='2025-12'
            for field in ('supplied_kwh','billed_kwh','peak_load_kw','amount_billed_rs','amount_paid_rs','outage_hours'):
                expected=before[field]
                if expected is None:
                    assert month[field] is None
                else:
                    if affected and field=='supplied_kwh':
                        expected/=1.14
                        corrected_rows+=1
                    close(month[field],expected)
    assert corrected_rows==40
    assert len(d['revision']['left'])==6 and not d['revision']['entered']
    assert d['revision']['coverage']['before_valid_energy_months']==d['revision']['coverage']['after_valid_energy_months']==466
    assert all(r['unexplained_rows']==0 for r in d['audit']['reconciliation'])
    audit=pd.read_csv(ROOT/'output/audit_log.csv')
    assert len(audit)==d['audit']['audit_actions']
    assert audit['reason'].notna().all()
    for stat in d['statistics']:
        assert stat['n']==40 and -1<=stat['spearman_rho']<=1
        assert 0<=stat['permutation_p']<=1
    with sqlite3.connect(ROOT/'model/citylight.sqlite') as c:
        assert not c.execute('PRAGMA foreign_key_check').fetchall()
        cols=[r[0] for r in c.execute('SELECT * FROM v_company_health').description]
        sql=dict(zip(cols,c.execute('SELECT * FROM v_company_health').fetchone()))
        close(sql['loss_pct'],d['company']['loss_pct'])
        close(sql['collection_pct'],d['company']['collection_pct'])
        close(sql['known_union_outage_hours'],d['company']['outage_hours'])
    notebook=json.loads((ROOT/'24I-2513_OEL.ipynb').read_text())
    for cell in notebook['cells']:
        if cell['cell_type']=='code' and ''.join(cell['source']).strip():
            assert cell['execution_count'] is not None,'Notebook has an unexecuted cell'
            assert all(o['output_type']!='error' for o in cell.get('outputs',[]))
    js=(ROOT/'web/data.js').read_text()
    assert json.loads(js.split('=',1)[1].strip().removesuffix(';'))==d, 'Browser data differ from trusted dashboard export'
    print('PASS: 40 feeder identities, 480 months, weighted regional ratios, all portfolio costs/exclusions/benefit closures, scenario monotonicity, event audit, feeder-level tests, relational BI measures, and executed notebook outputs.')

if __name__=='__main__':verify()
