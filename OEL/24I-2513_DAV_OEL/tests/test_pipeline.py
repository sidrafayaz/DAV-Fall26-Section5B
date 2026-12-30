"""Data-model and decision invariants, not duplicate implementations."""
import unittest,sys,json
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline as p

class CleaningTests(unittest.TestCase):
    def test_alias_and_spelling_canonicalization(self):
        self.assertEqual(p.namekey(' Well-Side-Feeder  '),'well side')
        self.assertEqual(p.namekey('Lakeside Fdr'),'lakeside')
    def test_slash_dates_are_day_first(self):
        self.assertEqual(p.parse_time('05/06/2025 18:45'),pd.Timestamp('2025-06-05 18:45'))
    def test_union_counts_overlap_once(self):
        spans=[(pd.Timestamp('2025-01-01 00:00'),pd.Timestamp('2025-01-01 03:00')),(pd.Timestamp('2025-01-01 02:00'),pd.Timestamp('2025-01-01 04:00'))]
        self.assertEqual(p.union_hours(spans),4)
    def test_unknown_denominators_are_not_zero(self):
        num=pd.Series([80.,None]);den=pd.Series([100.,100.])
        self.assertEqual(p.weighted_pct(num,den),80)

class OutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=json.loads((p.OUT/'dashboard.json').read_text())
    def test_population_and_month_grain(self):
        self.assertEqual(len(self.d['feeders']),40)
        self.assertEqual(len({f['id'] for f in self.d['feeders']}),40)
        self.assertTrue(all(len(f['months'])==12 for f in self.d['feeders']))
        frame=pd.read_csv(p.CLEAN/'fact_feeder_month.csv')
        self.assertEqual(len(frame),480);self.assertFalse(frame.duplicated(['feeder_id','month']).any())
    def test_reconciliation(self):
        for r in self.d['audit']['reconciliation']:
            self.assertEqual(r['raw_rows'],r['retained_rows']+r['exact_duplicate_rows_removed'])
            self.assertEqual(r['unexplained_rows'],0)
    def test_all_portfolios_feasible(self):
        for plan in self.d['plans'].values():
            self.assertLessEqual(plan['cost_m'],70)
            self.assertEqual(plan['cost_m'],sum(r['cost_m'] for r in plan['selections']))
            ids=[]
            for row in plan['selections']:
                ids.append(row['feeder_id']);self.assertFalse({'smart','community'}.issubset(row['options']))
                self.assertEqual(row['cost_m'],sum(p.COST[o] for o in row['options']))
            self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(self.d['plans']['balanced']['region_spend_m']),{'Central','Industrial','Suburban','Rural'})
        self.assertTrue(all(v>0 for plan in self.d['plans'].values() for v in plan['region_spend_m'].values()))
    def test_no_benefit_double_count_or_negative_forecast(self):
        lookup={f['id']:f for f in self.d['feeders']}
        for plan in self.d['plans'].values():
            for row in plan['selections']:
                f=lookup[row['feeder_id']]
                for s,b in row['benefits'].items():
                    self.assertLessEqual(b['energy_kwh'],f['unbilled_kwh'])
                    self.assertLessEqual(b['outage_hours'],f['outage_hours'])
                    self.assertAlmostEqual(b['cash_rs'],b['cabling_cash_rs']+b['receivable_recovery_rs'])
                    self.assertLessEqual(b['receivable_recovery_rs'],f['unpaid_rs'])
                self.assertLessEqual(row['benefits']['low']['cash_rs'],row['benefits']['high']['cash_rs'])
    def test_energy_coherence_and_warning_retention(self):
        e=pd.read_csv(p.CLEAN/'fact_energy_month.csv')
        valid=e[e.valid_balance]
        self.assertTrue((valid.billed_kwh<=valid.supplied_kwh).all())
        self.assertEqual(e.quality_flags.fillna('').str.contains('repeated_reading').sum(),9)
        self.assertEqual(e.quality_flags.fillna('').str.contains('unverified_grid_reading').sum(),1)
        self.assertEqual(e.quality_flags.fillna('').str.contains('partial_meter_month').sum(),1)
    def test_stats_unit_is_feeder(self):
        for x in self.d['statistics']:
            self.assertEqual(x['n'],40);self.assertGreaterEqual(x['bonferroni_p'],x['permutation_p'])
    def test_memo_budget_and_meter_scope(self):
        self.assertEqual(self.d['meta']['budget_m'],70)
        energy=pd.read_csv(p.CLEAN/'fact_energy_month.csv')
        register=pd.read_csv(p.CLEAN/'dim_feeder.csv').set_index('feeder_id')
        mask=energy.feeder_id.map(register.region).eq('Rural') & energy.month.between('2025-09','2025-12')
        self.assertEqual(int(mask.sum()),40)
        self.assertTrue((energy.loc[mask,'memo_correction_factor']==1/1.14).all())
        self.assertTrue((energy.loc[~mask,'memo_correction_factor']==1).all())
        for r in energy[mask].itertuples():
            self.assertAlmostEqual(r.supplied_kwh,r.recorded_supplied_kwh/1.14)
        original=pd.read_csv(p.ROOT/'history/original_feeder_month.csv')
        revised=pd.read_csv(p.CLEAN/'fact_feeder_month.csv')
        both=original.merge(revised,on=['feeder_id','month'],suffixes=('_before','_after'))
        for col in ['billed_kwh','amount_billed_rs','amount_paid_rs','peak_load_kw','outage_hours','loading_pct']:
            a=both[col+'_before'];b=both[col+'_after']
            self.assertTrue(((a==b)|(a.isna()&b.isna())).all(),col+' changed outside memo scope')
        self.assertEqual(len(self.d['revision']['left']),6)
        self.assertEqual(self.d['revision']['coverage']['common_valid_energy_months'],self.d['revision']['coverage']['after_valid_energy_months'])
    def test_memo_correction_cannot_be_applied_twice(self):
        register=pd.DataFrame([{'feeder_id':'r','region':'Rural'},{'feeder_id':'c','region':'Central'}])
        energy=pd.DataFrame([dict(feeder_id=f,month=m,supplied_kwh=114.,billed_kwh=80.,source_row=i,quality_flags='') for i,(f,m) in enumerate([('r','2025-09'),('r','2025-08'),('c','2025-09')],2)])
        corrected=p.apply_memo_correction(energy,register)
        self.assertAlmostEqual(corrected.iloc[0].supplied_kwh,100.)
        self.assertAlmostEqual(corrected.iloc[1].supplied_kwh,114.)
        self.assertAlmostEqual(corrected.iloc[2].supplied_kwh,114.)
        with self.assertRaises(ValueError):p.apply_memo_correction(corrected,register)
    def test_json_has_no_nan(self):
        text=(p.OUT/'dashboard.json').read_text()
        self.assertNotIn(': NaN',text);self.assertNotIn(': Infinity',text)

if __name__=='__main__':unittest.main()
