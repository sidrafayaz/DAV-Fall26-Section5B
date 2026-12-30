"""CityLight 2025: auditable source-to-decision analytics for 24I-2513.
Run: python pipeline.py. Raw files remain unchanged; output artifacts are regenerated.
"""
from pathlib import Path
from collections import Counter
from itertools import product
import json,re,hashlib,math
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parent
RAW=ROOT/'data/raw'; OUT=ROOT/'output'; CLEAN=ROOT/'data/processed'
RNG=np.random.default_rng(2513)
COST={'cabling':12,'transformer':15,'smart':8,'community':3}
EFFECT={'low':{'cabling':.30,'transformer':.45,'smart':.35,'community':.10},
        'base':{'cabling':.40,'transformer':.575,'smart':.475,'community':.175},
        'high':{'cabling':.50,'transformer':.70,'smart':.60,'community':.25}}
AUDIT=[]
ACTIVE_BUDGET_M=70

def audit(table,row,action,field,before,after,reason):
    AUDIT.append(dict(table=table,source_row=int(row),action=action,field=field,before=str(before),after=str(after),reason=reason))

def namekey(s):
    s=re.sub(r'\bfdr\b','feeder',str(s).lower().strip())
    s=re.sub(r'[^a-z0-9]+',' ',s).strip()
    return re.sub(r'\s+feeder$','',s)

def native(x):
    if isinstance(x,dict):return {str(k):native(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [native(v) for v in x]
    if isinstance(x,(np.integer,)):return int(x)
    if isinstance(x,(np.floating,)):return float(x) if math.isfinite(x) else None
    if isinstance(x,(pd.Timestamp,)):return x.isoformat()
    if isinstance(x,float) and not math.isfinite(x):return None
    if x is pd.NaT or x is pd.NA:return None
    return x

def dump(path,x):path.write_text(json.dumps(native(x),indent=2,allow_nan=False))

def read(name):
    d=pd.read_csv(RAW/(name+'.csv'));d['source_row']=np.arange(2,len(d)+2)
    return d

def dedup(d,table,subset):
    extra=d.duplicated(subset=subset,keep='first')
    for _,r in d[extra].iterrows():audit(table,r.source_row,'remove','row',r.drop('source_row').to_dict(),'duplicate excluded','Exact duplicate only; first source occurrence retained')
    return d[~extra].copy()

def canon(d,table,mapping):
    ids=[]
    for _,r in d.iterrows():
        k=namekey(r.feeder_name)
        if k not in mapping:raise ValueError(f'Unmapped feeder: {r.feeder_name}')
        fid,name=mapping[k];ids.append(fid)
        if r.feeder_name!=name:audit(table,r.source_row,'normalize','feeder_name',r.feeder_name,name,'Register identity; case/spacing/hyphen/Fdr variants or documented July rename')
    d['feeder_id']=ids
    return d

def parse_time(v):
    if pd.isna(v):return pd.NaT
    fmt='%d/%m/%Y %H:%M' if '/' in str(v) else '%Y-%m-%d %H:%M'
    return pd.to_datetime(v,format=fmt,errors='coerce')

def union_hours(intervals):
    spans=sorted((a,b) for a,b in intervals if pd.notna(a) and pd.notna(b) and b>a)
    if not spans:return 0.
    total=0.;a,b=spans[0]
    for c,d in spans[1:]:
        if c<=b:b=max(b,d)
        else:total+=(b-a).total_seconds()/3600;a,b=c,d
    return total+(b-a).total_seconds()/3600

def weighted_pct(numer,denom):
    valid=denom.notna() & numer.notna() & denom.gt(0)
    return float(100*numer[valid].sum()/denom[valid].sum()) if valid.any() else None


def clean():
    register=read('feeder_register');mapping={namekey(r.feeder_name):(r.feeder_id,r.feeder_name) for r in register.itertuples()}
    mapping['heritage']=mapping['court road'];mapping['new valley']=mapping['valley']
    register['capacity_kva']=register.transformer_capacity.map(lambda s:float(re.search(r'[\d.]+',s)[0])*(1000 if 'MVA' in s else 1))
    for r in register.itertuples():audit('feeder_register',r.source_row,'convert','transformer_capacity',r.transformer_capacity,r.capacity_kva,'Normalize kVA; MVA multiplied by 1000')
    notes=canon(read('field_notes'),'field_notes',mapping)
    energy=read('energy_records');energy=dedup(energy,'energy_records',[c for c in energy if c!='source_row']);energy=canon(energy,'energy_records',mapping)
    energy['supplied_kwh']=energy.energy_supplied*np.where(energy.energy_unit=='MWh',1000,1)
    energy['billed_kwh']=energy.energy_billed*np.where(energy.energy_unit=='MWh',1000,1)
    energy['peak_load_kw']=energy.peak_load*np.where(energy.load_unit=='MW',1000,1)
    for r in energy.itertuples():
        if r.energy_unit=='MWh':audit('energy_records',r.source_row,'convert','energy_unit','MWh','kWh','Supplied and billed energy multiplied by 1000')
        if r.load_unit=='MW':audit('energy_records',r.source_row,'convert','load_unit','MW','kW','Peak load multiplied by 1000')
    energy['quality_flags']='';energy['valid_balance']=True
    for i,r in energy.iterrows():
        flags=[]
        for c in ['supplied_kwh','billed_kwh','peak_load_kw']:
            if pd.isna(r[c]):flags.append('missing_'+c);audit('energy_records',r.source_row,'retain_unknown',c,'missing','null','No unsupported imputation; excluded only from measures requiring field')
            elif r[c]<0:
                flags.append('negative_'+c);energy.loc[i,c]=np.nan;audit('energy_records',r.source_row,'quarantine_value',c,r[c],'null','Negative physical reading unsupported; original remains in audit/raw')
        if pd.notna(energy.loc[i,'supplied_kwh']) and pd.notna(energy.loc[i,'billed_kwh']) and energy.loc[i,'billed_kwh']>energy.loc[i,'supplied_kwh']:
            flags.append('billing_exceeds_supply');audit('energy_records',r.source_row,'quarantine_balance','balance',r.billed_kwh-r.supplied_kwh,'ratio unavailable','Could be timing/meter mismatch; retain readings, do not label theft or clip loss to zero')
        name=mapping[namekey(r.feeder_name)][1]
        if name=='Dry Port Feeder' and r.month=='2025-05':
            flags.append('partial_meter_month');audit('energy_records',r.source_row,'exclude_comparison','balance',r.supplied_kwh,'partial coverage','6 May field note confirms meter replacement and partial-month supply; retain but exclude from loss comparisons')
        if name=='Canal Feeder' and r.month=='2025-10':
            flags.append('unverified_grid_reading');audit('energy_records',r.source_row,'retain_flagged','reading',r.supplied_kwh,r.supplied_kwh,'October field note unverified; retain with sensitivity analysis')
        energy.loc[i,'quality_flags']=';'.join(flags)
    # Repeated identical supplied/billed/load triplets for >=3 consecutive months are warnings, not fabricated corrections.
    for fid,g in energy.groupby('feeder_id'):
        g=g.sort_values('month');triples=list(zip(g.supplied_kwh,g.billed_kwh,g.peak_load_kw));run=[]
        for j in range(len(g)+1):
            if j<len(g) and (not run or triples[j]==triples[run[-1]]):run.append(j);continue
            if len(run)>=3:
                for j0 in run:
                    idx=g.index[j0];energy.loc[idx,'quality_flags']+=';repeated_reading';audit('energy_records',energy.loc[idx,'source_row'],'retain_flagged','reading',triples[j0],triples[j0],'Three or more consecutive identical energy/load triplets; retain pending meter verification')
            run=[j]
    energy['valid_balance']=energy.supplied_kwh.notna() & energy.billed_kwh.notna() & energy.supplied_kwh.gt(0) & energy.billed_kwh.le(energy.supplied_kwh) & ~energy.quality_flags.str.contains('partial_meter_month')
    energy['unbilled_kwh']=(energy.supplied_kwh-energy.billed_kwh).where(energy.valid_balance)
    energy['loss_pct']=(100*energy.unbilled_kwh/energy.supplied_kwh).where(energy.valid_balance)
    cap=register.set_index('feeder_id').capacity_kva
    energy['loading_pct']=100*energy.peak_load_kw/(energy.feeder_id.map(cap)*.9)
    energy['quality_flags']=energy.quality_flags.str.strip(';')
    assert not energy.duplicated(['feeder_id','month']).any(),'Conflicting feeder/month energy requires a manual policy'
    billing=read('billing_records');billing=dedup(billing,'billing_records',[c for c in billing if c!='source_row']);billing=canon(billing,'billing_records',mapping)
    tariffs={'dom.':'Domestic','ind.':'Industrial','domestic':'Domestic','industrial':'Industrial','commercial':'Commercial','agricultural':'Agricultural'}
    for i,r in billing.iterrows():
        val=tariffs[r.tariff_category.lower().strip()]
        if val!=r.tariff_category:audit('billing_records',r.source_row,'normalize','tariff_category',r.tariff_category,val,'Canonical tariff labels')
        billing.loc[i,'tariff_category']=val
        if pd.isna(r.amount_paid_rs):audit('billing_records',r.source_row,'retain_unknown','amount_paid_rs','missing','null','Unknown payment excluded from both numerator and matching denominator; never assume nonpayment')
        elif r.amount_paid_rs>r.amount_billed_rs:audit('billing_records',r.source_row,'retain_flagged','amount_paid_rs',r.amount_paid_rs,r.amount_paid_rs,'Overpayment could settle earlier arrears; recovery gaps clamped per tariff/month')
    assert not billing.duplicated(['feeder_id','month','tariff_category']).any()
    billing['payment_known']=billing.amount_paid_rs.notna()
    billing['matched_billed_rs']=billing.amount_billed_rs.where(billing.payment_known)
    billing['unpaid_rs']=(billing.amount_billed_rs-billing.amount_paid_rs).clip(lower=0).where(billing.payment_known)
    outages=read('outage_logs');outages=dedup(outages,'outage_logs',[c for c in outages if c!='source_row']);outages=canon(outages,'outage_logs',mapping)
    assert not outages.duplicated('outage_id').any()
    for c in ['start_time','restoration_time']:
        outages[c+'_parsed']=outages[c].map(parse_time)
        for r in outages.itertuples():
            val=getattr(r,c)
            if pd.notna(val) and '/' in str(val):audit('outage_logs',r.source_row,'normalize_date',c,val,getattr(r,c+'_parsed'),'Explicit DD/MM/YYYY parser; slash dates not guessed as US dates')
    outages['cause']=outages.reported_cause.str.strip().str.lower().str.capitalize()
    for r in outages.itertuples():
        if r.cause!=r.reported_cause:audit('outage_logs',r.source_row,'normalize','reported_cause',r.reported_cause,r.cause,'Case/whitespace normalization only')
    outages['valid_duration']=outages.start_time_parsed.notna() & outages.restoration_time_parsed.notna() & outages.restoration_time_parsed.gt(outages.start_time_parsed)
    for r in outages[~outages.valid_duration].itertuples():audit('outage_logs',r.source_row,'quarantine_duration','restoration_time',r.restoration_time,'duration unknown','Missing restoration or restoration before start; do not add 24h without evidence. Outage count retained; hours are observed lower bound')
    outages['duration_hours']=((outages.restoration_time_parsed-outages.start_time_parsed).dt.total_seconds()/3600).where(outages.valid_duration)
    for r in outages[outages.duration_hours>=8].itertuples():audit('outage_logs',r.source_row,'retain_extreme','duration_hours',r.duration_hours,r.duration_hours,'Long positive outage retained as reliability warning, not erased as outlier')
    for name,d in [('dim_feeder',register),('field_notes',notes),('fact_energy_month',energy),('fact_billing_tariff_month',billing),('fact_outage',outages)]:d.to_csv(CLEAN/(name+'.csv'),index=False)
    return register,notes,energy,billing,outages


def aggregate(register,notes,energy,billing,outages,budget_m=ACTIVE_BUDGET_M):
    bm=billing.groupby(['feeder_id','month']).agg(amount_billed_rs=('amount_billed_rs','sum'),amount_paid_rs=('amount_paid_rs',lambda s:s.sum(min_count=1)),matched_billed_rs=('matched_billed_rs',lambda s:s.sum(min_count=1)),unpaid_rs=('unpaid_rs',lambda s:s.sum(min_count=1)),known_payment_rows=('payment_known','sum'),payment_rows=('payment_known','size')).reset_index()
    bm['collection_pct']=100*bm.amount_paid_rs/bm.matched_billed_rs
    calendar=pd.DataFrame(product(register.feeder_id,[f'2025-{m:02d}' for m in range(1,13)]),columns=['feeder_id','month'])
    monthly=calendar.merge(energy[['feeder_id','month','supplied_kwh','billed_kwh','peak_load_kw','unbilled_kwh','loss_pct','loading_pct','valid_balance','quality_flags']],on=['feeder_id','month'],how='left',validate='one_to_one').merge(bm,on=['feeder_id','month'],how='left',validate='one_to_one')
    duration_rows=[];spans_all=0;naive=0
    for fid in register.feeder_id:
        allf=outages[outages.feeder_id==fid];valid=allf[allf.valid_duration]
        for month in calendar.month.unique():
            start=pd.Timestamp(month+'-01');end=start+pd.offsets.MonthBegin(1)
            spans=[];other=[];overload=[]
            for r in valid.itertuples():
                a=max(start,r.start_time_parsed);b=min(end,r.restoration_time_parsed)
                if b>a:
                    spans.append((a,b));(overload if r.cause=='Overload' else other).append((a,b))
            hours=union_hours(spans);non=union_hours(other);exclusive=max(0,hours-non)
            naive+=sum((b-a).total_seconds()/3600 for a,b in spans);spans_all+=hours
            starts=allf[(allf.start_time_parsed>=start)&(allf.start_time_parsed<end)]
            duration_rows.append((fid,month,hours,exclusive,union_hours(overload),len(starts),int((~starts.valid_duration).sum())))
    om=pd.DataFrame(duration_rows,columns=['feeder_id','month','outage_hours','overload_outage_hours','recorded_overload_hours','outage_count','unknown_duration_count'])
    monthly=monthly.merge(om,on=['feeder_id','month'],validate='one_to_one')
    monthly.to_csv(CLEAN/'fact_feeder_month.csv',index=False)
    dimmonth=pd.DataFrame({'month':sorted(monthly.month.unique())})
    dimmonth['date']=dimmonth.month+'-01';dimmonth['year']=2025;dimmonth['month_number']=range(1,13);dimmonth['quarter']=((dimmonth.month_number-1)//3)+1
    dimmonth.to_csv(CLEAN/'dim_month.csv',index=False)
    pd.DataFrame({'tariff_category':sorted(billing.tariff_category.unique())}).to_csv(CLEAN/'dim_tariff.csv',index=False)
    feeders=[]
    for r in register.itertuples():
        g=monthly[monthly.feeder_id==r.feeder_id].sort_values('month');v=g[g.valid_balance]
        gnotes=notes[notes.feeder_id==r.feeder_id]
        flags=sorted({f for value in g.quality_flags.dropna() for f in str(value).split(';') if f})
        if g.unknown_duration_count.sum():flags.append('unknown_outage_durations')
        if g.known_payment_rows.sum()<g.payment_rows.sum():flags.append('incomplete_payment_coverage')
        q1=g[g.month.le('2025-03')];q4=g[g.month.ge('2025-10')]
        l1=weighted_pct(q1.unbilled_kwh,q1.supplied_kwh);l4=weighted_pct(q4.unbilled_kwh,q4.supplied_kwh)
        # Matched same-month effective collected tariff; exclude unknown partial balances.
        known=g[g.valid_balance & g.billed_kwh.gt(0) & g.amount_paid_rs.notna() & g.known_payment_rows.eq(g.payment_rows)]
        cash_yield=float(known.amount_paid_rs.sum()/known.billed_kwh.sum()) if len(known) else 0.
        f=dict(id=r.feeder_id,name=r.feeder_name,region=r.region,consumers=int(r.consumer_count),consumer_types=r.consumer_types,capacity_kva=float(r.capacity_kva),
            supplied_kwh=float(v.supplied_kwh.sum()),billed_kwh=float(v.billed_kwh.sum()),unbilled_kwh=float(v.unbilled_kwh.sum()),loss_pct=weighted_pct(v.unbilled_kwh,v.supplied_kwh),
            amount_billed_rs=float(g.amount_billed_rs.sum()),amount_paid_rs=float(g.amount_paid_rs.sum()),matched_billed_rs=float(g.matched_billed_rs.sum()),unpaid_rs=float(g.unpaid_rs.sum()),collection_pct=weighted_pct(g.amount_paid_rs,g.matched_billed_rs),
            outage_hours=float(g.outage_hours.sum()),overload_outage_hours=float(g.overload_outage_hours.sum()),recorded_overload_hours=float(g.recorded_overload_hours.sum()),outage_count=int(g.outage_count.sum()),unknown_outage_count=int(g.unknown_duration_count.sum()),
            peak_load_kw=float(g.peak_load_kw.max()),loading_pct=float(g.loading_pct.max()),overloaded_months=int(g.loading_pct.gt(100).sum()),
            loss_change_pp=l4-l1 if l1 is not None and l4 is not None else None,energy_valid_months=len(v),payment_coverage_pct=100*float(g.known_payment_rows.sum()/g.payment_rows.sum()),cash_yield_rs_kwh=cash_yield,
            quality_flags=flags,notes=[dict(date=n.date,note=n.note) for n in gnotes.itertuples()],months=g.drop(columns=['feeder_id']).to_dict('records'))
        feeders.append(f)
    frame=pd.DataFrame(feeders)
    # Percentile ranks avoid industrial scale dominating priority; explicit weights.
    components={c:frame[c].rank(pct=True) for c in ['loss_pct','unpaid_rs','outage_hours','loading_pct']}
    score=100*(.30*components['loss_pct']+.25*(100-frame.collection_pct).rank(pct=True)+.30*components['outage_hours']+.15*components['loading_pct'])
    for i,f in enumerate(feeders):
        f['priority_score']=float(score.iloc[i])
        f['diagnosis']=[label for label,condition in [('Unbilled energy needs investigation',f['loss_pct']>=25),('Payment recovery pressure',f['collection_pct']<85),('Peak exceeds assumed real-power capacity',f['loading_pct']>100),('Reliability needs attention',f['outage_hours']>=75)] if condition] or ['Monitor routine performance']
    frame=pd.DataFrame(feeders)
    regions=[]
    for name in sorted(frame.region.unique()):
        g=frame[frame.region==name]
        regions.append(dict(name=name,consumers=int(g.consumers.sum()),feeders=len(g),supplied_kwh=float(g.supplied_kwh.sum()),billed_kwh=float(g.billed_kwh.sum()),unbilled_kwh=float(g.unbilled_kwh.sum()),loss_pct=float(100*g.unbilled_kwh.sum()/g.supplied_kwh.sum()),mean_feeder_loss_pct=float(g.loss_pct.mean()),min_feeder_loss_pct=float(g.loss_pct.min()),max_feeder_loss_pct=float(g.loss_pct.max()),collection_pct=float(100*g.amount_paid_rs.sum()/g.matched_billed_rs.sum()),outage_hours=float(g.outage_hours.sum()),consumer_weighted_outage_hours=float((g.outage_hours*g.consumers).sum()/g.consumers.sum()),amount_billed_rs=float(g.amount_billed_rs.sum()),amount_paid_rs=float(g.amount_paid_rs.sum()),unpaid_rs=float(g.unpaid_rs.sum())))
    company=dict(feeders=40,consumers=int(frame.consumers.sum()),supplied_kwh=float(frame.supplied_kwh.sum()),billed_kwh=float(frame.billed_kwh.sum()),unbilled_kwh=float(frame.unbilled_kwh.sum()),loss_pct=float(100*frame.unbilled_kwh.sum()/frame.supplied_kwh.sum()),amount_billed_rs=float(frame.amount_billed_rs.sum()),amount_paid_rs=float(frame.amount_paid_rs.sum()),unpaid_rs=float(frame.unpaid_rs.sum()),collection_pct=float(100*frame.amount_paid_rs.sum()/frame.matched_billed_rs.sum()),outage_hours=float(frame.outage_hours.sum()),overload_outage_hours=float(frame.overload_outage_hours.sum()),consumer_weighted_outage_hours=float((frame.outage_hours*frame.consumers).sum()/frame.consumers.sum()),unknown_outage_count=int(frame.unknown_outage_count.sum()),overlap_hours_removed=float(naive-spans_all),budget_m=budget_m)
    frame.drop(columns=['months','notes','quality_flags','diagnosis']).to_csv(OUT/'feeder_features.csv',index=False)
    pd.DataFrame(regions).to_csv(OUT/'regional_summary.csv',index=False)
    return feeders,regions,company,monthly


def benefits(feeder,options,scenario='base',energy_scale=1):
    e=EFFECT[scenario];energy=feeder['unbilled_kwh']*e['cabling']*energy_scale if 'cabling' in options else 0.
    recovery='smart' if 'smart' in options else 'community' if 'community' in options else None
    cash=energy*feeder['cash_yield_rs_kwh']+(feeder['unpaid_rs']*e[recovery] if recovery else 0.)
    hours=feeder['overload_outage_hours']*e['transformer'] if 'transformer' in options else 0.
    return dict(cash_rs=float(cash),cabling_cash_rs=float(energy*feeder['cash_yield_rs_kwh']),receivable_recovery_rs=float(feeder['unpaid_rs']*e[recovery] if recovery else 0.),energy_kwh=float(energy),outage_hours=float(hours),customer_outage_hours=float(hours*feeder['consumers']))


def optimize(feeders,strategy,scales=None,budget_m=ACTIVE_BUDGET_M,require_all_regions=True):
    regions=sorted({f['region'] for f in feeders});rm={r:1<<i for i,r in enumerate(regions)}
    bundles=[[]]+[[k for k,v in zip(['cabling','transformer'],(c,t)) if v]+([rec] if rec else []) for c,t,rec in product([0,1],[0,1],[None,'smart','community']) if c or t or rec]
    cash_max=max(benefits(f,['cabling','smart'])['cash_rs'] for f in feeders)
    rel_max=max(benefits(f,['transformer'])['customer_outage_hours'] for f in feeders)
    # A welfare score is a stated preference model, not a causal estimate.
    def objective(f,opts,b):
        if not opts:return 0.
        cash=b['cash_rs']/cash_max;reliability=b['customer_outage_hours']/rel_max
        need=f['priority_score']/100
        access=(f['consumers']/max(x['consumers'] for x in feeders))*need
        if strategy=='finance':return cash
        if strategy=='reliability':return reliability+.001*cash
        return .50*cash+.40*reliability+.10*access
    dp={(0,0):(0.,[])}
    for f in feeders:
        choices=[]
        for opts in bundles:
            cost=sum(COST[o] for o in opts)
            b=benefits(f,opts,energy_scale=(scales or {}).get(f['id'],1))
            choices.append((opts,cost,objective(f,opts,b),rm[f['region']] if opts else 0))
        nxt={}
        for (spent,mask),(score,path) in dp.items():
            for opts,cost,value,bit in choices:
                if spent+cost>budget_m:continue
                key=(spent+cost,mask|bit);candidate=score+value
                if key not in nxt or candidate>nxt[key][0]+1e-12:nxt[key]=(candidate,path+[(f['id'],opts)] if opts else path)
        dp=nxt
    valid=[(score,-spent,mask,path) for (spent,mask),(score,path) in dp.items() if not require_all_regions or mask==(1<<len(regions))-1]
    score,negspent,mask,path=max(valid,key=lambda x:(x[0],x[1]));lookup={f['id']:f for f in feeders};selected=[]
    for fid,opts in path:
        f=lookup[fid];why=[]
        if 'cabling' in opts:why.append(f"{f['loss_pct']:.1f}% observed unbilled energy")
        if 'smart' in opts or 'community' in opts:why.append(f"Rs {f['unpaid_rs']/1e6:.2f}m observed payment gap")
        if 'transformer' in opts:why.append(f"{f['loading_pct']:.0f}% peak loading; {f['overload_outage_hours']:.1f} exclusive overload outage hours")
        selected.append(dict(feeder_id=fid,feeder_name=f['name'],region=f['region'],options=opts,cost_m=sum(COST[o] for o in opts),reason='; '.join(why),benefits={s:benefits(f,opts,s,(scales or {}).get(fid,1)) for s in EFFECT}))
    totals={}
    for s in EFFECT:
        b={k:sum(r['benefits'][s][k] for r in selected) for k in ['cash_rs','cabling_cash_rs','receivable_recovery_rs','energy_kwh','outage_hours','customer_outage_hours']}
        b['payback_years']=(-negspent)*1e6/b['cash_rs'] if b['cash_rs']>0 else None
        b['first_year_capex_recovery_pct']=100*b['cash_rs']/((-negspent)*1e6)
        b['payback_basis']='Conditional annual recurring-gap scenario; one-time receivable recovery alone does not establish multi-year payback'
        totals[s]=b
    region_spend={r:sum(s['cost_m'] for s in selected if s['region']==r) for r in regions}
    region_consumers={r:sum(f['consumers'] for f in feeders if f['region']==r) for r in regions};totalcons=sum(region_consumers.values())
    fairness=[dict(region=r,spend_m=region_spend[r],spend_share_pct=100*region_spend[r]/(-negspent),consumer_share_pct=100*region_consumers[r]/totalcons,spend_to_consumer_share=(region_spend[r]/(-negspent))/(region_consumers[r]/totalcons)) for r in regions]
    return dict(name={'balanced':'Balanced recovery','finance':'Cash first','reliability':'Reliability first'}[strategy],strategy=strategy,cost_m=-negspent,unspent_m=budget_m+negspent,selections=selected,benefits=totals,region_spend_m=region_spend,fairness=fairness,objective_score=score,constraints=dict(budget_m=budget_m,all_regions_required=require_all_regions,smart_community_exclusive=True),selection_method='Exact multiple-choice dynamic programming at Rs1m budget increments; global optimum for this stated additive objective')


def stats(feeders):
    frame=pd.DataFrame(feeders);results=[]
    for x,y in [('loading_pct','outage_hours'),('loss_pct','collection_pct')]:
        a=frame[x].to_numpy(float);b=frame[y].to_numpy(float)
        if y=='collection_pct':b=100-b;label='Unbilled energy vs non-collection';yn='noncollection_pct'
        else:label='Peak loading vs outage hours';yn=y
        obs=float(spearmanr(a,b).statistic)
        perm=np.array([spearmanr(a,RNG.permutation(b)).statistic for _ in range(5000)])
        p=(1+int((np.abs(perm)>=abs(obs)).sum()))/5001
        boot=[]
        for _ in range(2000):
            ids=RNG.integers(0,len(a),len(a));boot.append(spearmanr(a[ids],b[ids]).statistic)
        within=[]
        for r,g in frame.groupby('region'):
            yy=100-g.collection_pct if y=='collection_pct' else g[y]
            within.append(dict(region=r,n=len(g),rho=float(spearmanr(g[x],yy).statistic)))
        results.append(dict(label=label,x=x,y=yn,n=len(a),spearman_rho=obs,permutation_p=p,bonferroni_p=min(1,p*2),bootstrap_ci95=[float(np.nanquantile(boot,.025)),float(np.nanquantile(boot,.975))],within_regions=within,interpretation='Feeder-level association only. Region, consumer mix, seasonality and measurement error confound the relationship; not an intervention effect.'))
    return results



def apply_memo_correction(energy,register):
    """Apply the confirmed fault exactly once to a freshly cleaned raw-derived frame."""
    e=energy.copy()
    if 'memo_correction_factor' in e and e.memo_correction_factor.ne(1).any():
        raise ValueError('Memo correction already applied; rerun clean() from immutable raw sources')
    rural=set(register.loc[register.region.eq('Rural'),'feeder_id'])
    mask=e.feeder_id.isin(rural) & e.month.between('2025-09','2025-12')
    e['recorded_supplied_kwh']=e.supplied_kwh
    e['memo_correction_factor']=1.
    for idx,r in e[mask].iterrows():
        e.loc[idx,'supplied_kwh']=r.supplied_kwh/1.14
        e.loc[idx,'memo_correction_factor']=1/1.14
        e.loc[idx,'quality_flags']=(str(r.quality_flags)+';confirmed_rural_meter_correction').strip(';')
        audit('energy_records',r.source_row,'memo_correct','supplied_kwh',r.supplied_kwh,e.loc[idx,'supplied_kwh'],
              'Emergency Board Memo: Rural Sept–Dec 2025 recorded = actual × 1.14; divide supplied kWh by 1.14 only. Billed/payment/load/outage unchanged')
    e['valid_balance']=e.supplied_kwh.notna() & e.billed_kwh.notna() & e.supplied_kwh.gt(0) & e.billed_kwh.le(e.supplied_kwh) & ~e.quality_flags.str.contains('partial_meter_month')
    for idx,r in e[mask & e.billed_kwh.gt(e.supplied_kwh)].iterrows():
        e.loc[idx,'quality_flags']+=';billing_exceeds_corrected_supply'
        audit('energy_records',r.source_row,'quarantine_corrected_balance','balance',r.billed_kwh-r.supplied_kwh,'ratio unavailable',
              'Confirmed meter correction yields billed>supplied; retain corrected readings, do not force a negative loss into a valid ratio')
    e['unbilled_kwh']=(e.supplied_kwh-e.billed_kwh).where(e.valid_balance)
    e['loss_pct']=(100*e.unbilled_kwh/e.supplied_kwh).where(e.valid_balance)
    return e


def build_revision(original,feeders,regions,company,plans,budget_only,energy):
    before=original['plans']['balanced'];after=plans['balanced']
    old={r['feeder_id']:r for r in before['selections']};new={r['feeder_id']:r for r in after['selections']}
    ids_before=set(old);ids_after=set(new)
    oldfeed={f['id']:f for f in original['feeders']};newfeed={f['id']:f for f in feeders}
    budgetids={r['feeder_id'] for r in budget_only['selections']}
    entered=[];left=[];changed=[]
    for fid in sorted(ids_after-ids_before):
        r=new[fid]
        entered.append({k:r[k] for k in ['feeder_id','feeder_name','region','options']}|dict(reason='Selected by the revised Rs 70m four-region portfolio after priorities were recomputed; '+r['reason']))
    for fid in sorted(ids_before-ids_after):
        r=old[fid]
        reason='Removed by the Rs 30m budget cut under the stated objective; no claim that the feeder no longer needs help.' if fid not in budgetids else 'Budget-only portfolio retained this feeder; correction-driven priority changes shifted the final allocation.'
        left.append({k:r[k] for k in ['feeder_id','feeder_name','region','options']}|dict(reason=reason))
    for fid in sorted(ids_before&ids_after):
        if old[fid]['options']!=new[fid]['options']:
            changed.append(dict(feeder_id=fid,feeder_name=new[fid]['feeder_name'],region=new[fid]['region'],before_options=old[fid]['options'],after_options=new[fid]['options'],reason='Still funded, with a different bundle to fit the smaller budget and revised relative priorities.'))
    disadvantaged=[]
    for region in sorted({f['region'] for f in feeders}):
        bs=before['region_spend_m'][region];a=after['region_spend_m'][region]
        bc=sum(oldfeed[i]['consumers'] for i in ids_before if oldfeed[i]['region']==region)
        ac=sum(newfeed[i]['consumers'] for i in ids_after if newfeed[i]['region']==region)
        disadvantaged.append(dict(region=region,before_spend_m=bs,after_spend_m=a,spend_change_m=a-bs,before_selected_consumers=bc,after_selected_consumers=ac,
             explanation=('Lower investment or fewer consumers on selected feeders; deferments need a public timeline and service safeguards.' if a<bs or ac<bc else 'No reduction in this region under these exposure measures; this does not guarantee equal treatment within the region.')))
    br=next(r for r in original['regions'] if r['name']=='Rural');ar=next(r for r in regions if r['name']=='Rural')
    figs=[dict(metric='company_loss_pct',label='Company observed unbilled energy',before=original['company']['loss_pct'],after=company['loss_pct'],unit='percent'),
          dict(metric='rural_loss_pct',label='Rural observed unbilled energy',before=br['loss_pct'],after=ar['loss_pct'],unit='percent'),
          dict(metric='company_supplied_kwh',label='Company coherent-month supplied energy',before=original['company']['supplied_kwh'],after=company['supplied_kwh'],unit='kWh'),
          dict(metric='budget_m',label='Investment budget',before=100,after=ACTIVE_BUDGET_M,unit='Rs million'),
          dict(metric='base_cash_rs',label='Modeled base cash equivalent',before=before['benefits']['base']['cash_rs'],after=after['benefits']['base']['cash_rs'],unit='Rs'),
          dict(metric='base_outage_hours',label='Modeled base known interruption hours avoided',before=before['benefits']['base']['outage_hours'],after=after['benefits']['base']['outage_hours'],unit='feeder hours')]
    before_valid={(f['id'],row['month']) for f in original['feeders'] for row in f['months'] if row['valid_balance']}
    after_valid={(f['id'],row['month']) for f in feeders for row in f['months'] if row['valid_balance']}
    common=before_valid&after_valid
    before_rows=[row for f in original['feeders'] for row in f['months'] if (f['id'],row['month']) in common]
    after_rows=[row for f in feeders for row in f['months'] if (f['id'],row['month']) in common]
    coverage=dict(before_valid_energy_months=len(before_valid),after_valid_energy_months=len(after_valid),common_valid_energy_months=len(common),
        total_feeder_months=len(feeders)*12,before_common_loss_pct=100*sum(row['unbilled_kwh'] for row in before_rows)/sum(row['supplied_kwh'] for row in before_rows),
        after_common_loss_pct=100*sum(row['unbilled_kwh'] for row in after_rows)/sum(row['supplied_kwh'] for row in after_rows),
        interpretation='Both loss ratios use coherent paired supplied/billed months. The common-support comparison holds the set of feeder-months fixed; unknown and inconsistent readings are not imputed.')
    fixed_budget=dict(entered=sorted(ids_after-budgetids),left=sorted(budgetids-ids_after),
        option_changes=[dict(feeder_id=i,before_options=next(r['options'] for r in budget_only['selections'] if r['feeder_id']==i),after_options=new[i]['options']) for i in sorted(ids_after&budgetids) if next(r['options'] for r in budget_only['selections'] if r['feeder_id']==i)!=new[i]['options']],
        interpretation='Compare 70m uncorrected with 70m corrected under the same all-region rule. No feeder or action change here means the observed roster revision is attributable to the smaller budget under this model, while metering evidence still changes loss metrics and priorities.')
    return dict(coverage=coverage,changes_due_to_correction_at_fixed_budget=fixed_budget,memo=dict(budget_before_m=100,budget_after_m=ACTIVE_BUDGET_M,correction='Rural supplied kWh Sept–Dec 2025 divided by 1.14; billed energy, payments, peak load and outages unchanged',corrected_rows=int(energy.memo_correction_factor.ne(1).sum()),formula='actual = recorded / 1.14',all_regions_required=True),
        before=dict(company=original['company'],regions=original['regions'],plan=before),after=dict(company=company,regions=regions,plan=after),entered=entered,left=left,retained=sorted(ids_before&ids_after),option_changes=changed,
        disadvantaged=disadvantaged,key_figures=figs,budget_only_counterfactual=dict(plan=budget_only,description='Original uncorrected data with the Rs 70m budget and all-region condition, isolating budget/constraint effects from the metering correction'),
        priority_changes=[dict(feeder_id=f['id'],feeder_name=f['name'],region=f['region'],before_priority=oldfeed[f['id']]['priority_score'],after_priority=f['priority_score'],before_loss_pct=oldfeed[f['id']]['loss_pct'],after_loss_pct=f['loss_pct']) for f in feeders],
        public_message='The board lost Rs 30m of funding. Corrected Rural meter data reduce the recorded energy gap; this is a measurement correction, not proof of improved service or reduced wrongdoing. All four regions still receive at least one improvement. Deferred feeders retain documented needs and must receive explanations, safety maintenance and a review date.',
        uncertainties=['The 14% correction applies to supplied energy only; it does not improve outages, collections or transformer loading.',
          'The confirmed regional correction does not validate every remaining reading or tell us what share of residual unbilled energy is technical loss, meter error or unauthorized use.',
          'Lower regional loss percentages can change relative priority without removing reliability or payment problems.',
          'Effects remain uncertain; cash is gross and conditional, not a forecast of net profit. One-off arrears recovery cannot be repeated indefinitely.',
          'At least one improvement per region is a representation constraint, not a proof of demographic fairness; disadvantaged groups are identified by location and deferred service, not assumed income or blame.'])


def run():
    global AUDIT,RNG
    AUDIT=[];RNG=np.random.default_rng(2513)
    OUT.mkdir(exist_ok=True);CLEAN.mkdir(parents=True,exist_ok=True)
    register,notes,energy,billing,outages=clean()
    # Reconstruct the original decision from unchanged sources before applying the new evidence.
    original_feeders,original_regions,original_company,original_monthly=aggregate(register,notes,energy,billing,outages,budget_m=100)
    original_plans={s:optimize(original_feeders,s,budget_m=100,require_all_regions=(s=='balanced')) for s in ['balanced','finance','reliability']}
    original_snapshot=dict(company=original_company,regions=original_regions,feeders=original_feeders,plans=original_plans,
        provenance='Deterministic reconstruction of the pre-memo Rs 100m decision from original raw data; no metering correction applied')
    history=ROOT/'history';history.mkdir(exist_ok=True)
    dump(history/'reconstructed_original.json',original_snapshot)
    if not (history/'original_dashboard.json').exists():
        dump(history/'original_dashboard.json',original_snapshot)
    original_monthly.to_csv(history/'original_feeder_month.csv',index=False)
    energy=apply_memo_correction(energy,register)
    energy.to_csv(CLEAN/'fact_energy_month.csv',index=False)
    feeders,regions,company,monthly=aggregate(register,notes,energy,billing,outages)
    plans={s:optimize(feeders,s) for s in ['balanced','finance','reliability']}
    budget_only=optimize(original_feeders,'balanced',budget_m=ACTIVE_BUDGET_M,require_all_regions=True)
    revision=build_revision(original_snapshot,feeders,regions,company,plans,budget_only,energy)
    dump(OUT/'revision.json',revision)
    pd.DataFrame(revision['key_figures']).to_csv(OUT/'revision_key_figures.csv',index=False)
    pd.DataFrame([dict(change='entered',**r) for r in revision['entered']]+[dict(change='left',**r) for r in revision['left']]+[dict(change='option_changed',**r) for r in revision['option_changes']]).to_csv(OUT/'feeder_changes.csv',index=False)
    pd.DataFrame(revision['priority_changes']).to_csv(OUT/'priority_changes.csv',index=False)
    # Re-estimate the recommended plan after excluding all flagged-but-retained balance months.
    scales={}
    for f in feeders:
        g=monthly[monthly.feeder_id==f['id']];trusted=g[g.valid_balance & ~g.quality_flags.str.contains('repeated_reading|unverified_grid_reading',na=False)]
        scales[f['id']]=float(trusted.unbilled_kwh.sum()/f['unbilled_kwh']) if f['unbilled_kwh'] else 1.
    conservative=optimize(feeders,'balanced',scales)
    selectedids={r['feeder_id'] for r in plans['balanced']['selections']}
    consids={r['feeder_id'] for r in conservative['selections']}
    statistics=stats(feeders)
    auditframe=pd.DataFrame(AUDIT);auditframe.to_csv(OUT/'audit_log.csv',index=False)
    recon=[]
    for table in ['energy_records','billing_records','outage_logs']:
        rows=len(pd.read_csv(RAW/(table+'.csv')));removed=sum((auditframe.table==table)&(auditframe.action=='remove'))
        recon.append(dict(table=table,raw_rows=rows,exact_duplicate_rows_removed=int(removed),retained_rows=rows-int(removed),unexplained_rows=0))
    summary=dict(raw_rows=sum(len(pd.read_csv(p)) for p in RAW.glob('*.csv')),audit_actions=len(AUDIT),affected_source_rows=len(auditframe[['table','source_row']].drop_duplicates()),actions=Counter(auditframe.action),reconciliation=recon,issues_by_reason=dict(Counter(auditframe.reason)),unknown_outage_durations=company['unknown_outage_count'],policy='No imputation. Exact duplicates removed; physical impossibilities quarantined at field/metric level; warnings retained. Every action preserves source row, before, after and reason.')
    assumptions=[
        'Supplied CityLight data are synthetic, calendar year 2025. Active output implements the Emergency Board Memo: Rs 70m budget and at least one improvement in each of four regions for every strategy.',
        'Confirmed Rural grid-meter over-report Sept–Dec 2025 is corrected as actual supplied_kWh=recorded supplied_kWh/1.14. This is not a 14% subtraction and not 14 percentage points. Billed energy, payments, peak load and outages are unchanged. Raw files remain immutable.',
        'Power factor 0.9 from the data dictionary; loading = peak kW/(capacity kVA×0.9). Peak loading is a monthly maximum, not sustained loading.',
        'Loss ratios use matched coherent supplied/billed months only; partial meter May at Dry Port is excluded. Totals are observed coverage, not extrapolated annual full coverage.',
        'Collection ratio uses paid totals divided by matching billed rows with known payments. Missing payments are not zero. Payment gap is max(billed-paid,0) per tariff/month; not verified aged receivables.',
        'Outage hours are unioned intervals per feeder/month; concurrent interruptions count once. Unknown or negative durations excluded from hours but retained in counts. Hours are a known-duration lower bound, not SAIDI.',
        'Transformer benefits reduce exclusive Overload hours only: union(all causes) minus union(non-Overload causes), so overlapping causes do not overstate restored service. Consumer-hours are full-feeder exposure proxy, not measured affected-customer hours.',
        'Cabling cash equivalent = recovered unbilled kWh × observed collected rupees per billed kWh in complete matched months. This assumes recovered energy becomes billable/collectible; it is gross cash, not net profit and does not prove theft.',
        'Smart/community recovery applies only to the existing observed payment gap. No simultaneous smart and community on one feeder; no recovery uplift credited to newly regularized cabling units, avoiding double count.',
        'Low/base/high effectiveness: cabling30/40/50%; transformer45/57.5/70%; smart35/47.5/60%; community10/17.5/25%. Effects are assumptions from the brief, not causal estimates from correlations.',
        'Conditional simple payback = capex/gross cash equivalent assuming the same annual avoidable loss/payment-gap profile recurs. One-time settlement alone cannot be annualized indefinitely. O&M, discount rates, procurement cost and rollout delays are unavailable.',
        'Balanced objective: 50% cash,40% customer-exposure reliability,10% consumer-weighted need; component benefits normalized to maximum single-feeder potential. Every region must receive at least one selected feeder in every revised strategy. Representation is not proof of fairness; spend-to-consumer-share is disclosed.',
        'Priority weights:30% loss percentile,25% non-collection percentile,30% outage-hours percentile,15% loading percentile. No demographic attribute is used to label wrongdoing.',
        'Repeated Lakeside readings and unverified October Canal reading are retained in baseline; a conservative sensitivity removes those months from cabling potential and reoptimizes.'
    ]
    dashboard=dict(meta=dict(title='CityLight Recovery Observatory',roll_number='24I-2513',year=2025,currency='PKR',synthetic=True,feeder_count=40,budget_m=ACTIVE_BUDGET_M,revision='Emergency Board Memo applied',source='CityLight_student_data.zip plus Open_Ended_Lab_Memo.docx'),revision=revision,company=company,feeders=feeders,regions=regions,plans=plans,statistics=statistics,audit=summary,assumptions=assumptions,
        sensitivity=dict(description='Exclude repeated-reading and unverified-grid-warning balance months from cabling potential, retain all other evidence; reoptimize same constraints.',plan=conservative,retained_selected_feeders=sorted(selectedids&consids),changed_selected_feeders=sorted(selectedids^consids)))
    dump(OUT/'dashboard.json',dashboard)
    if (ROOT/'web').exists():
        (ROOT/'web/data.js').write_text('window.CITYLIGHT_DATA = '+json.dumps(native(dashboard),separators=(',',':'),allow_nan=False)+';\n')
    dump(OUT/'metrics.json',dict(company=company,plans=plans,statistics=statistics,audit=summary,sensitivity=dashboard['sensitivity'],revision=revision,assumptions=assumptions))
    source_manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(RAW.glob('*')) if p.is_file()}
    memo_path=ROOT/'reference/Open_Ended_Lab_Memo.docx'
    if memo_path.exists():source_manifest['reference/Open_Ended_Lab_Memo.docx']=hashlib.sha256(memo_path.read_bytes()).hexdigest()
    dump(OUT/'source_manifest.json',source_manifest)
    pd.DataFrame([dict(strategy=s,**{k:v for k,v in row.items() if k!='benefits'},**{scenario+'_'+key:val for scenario,b in row['benefits'].items() for key,val in b.items()}) for s,plan in plans.items() for row in plan['selections']]).to_csv(OUT/'investment_selections.csv',index=False)
    pd.DataFrame([dict(strategy=s,scenario=q,cost_m=p['cost_m'],**b) for s,p in plans.items() for q,b in p['benefits'].items()]).to_csv(OUT/'scenario_comparison.csv',index=False)
    log=[dict(decision='Emergency memo',choice='Correct Rural Sep-Dec supplied energy by division by 1.14; rerun every measure;70m cap and four-region condition for all strategies',alternative='Multiply by0.86 or silently update plan without correcting data',reason='Recorded=actual×1.14 per confirmed engineering finding; versioned original and revised decisions preserved'),dict(decision='Identity',choice='Register feeder_id plus documented July aliases',alternative='Fuzzy matching without register',reason='Deterministic reversible mapping; no accidental feeder merge'),dict(decision='Unknown readings',choice='Null and matched-denominator measures',alternative='Mean imputation or missing=zero',reason='Avoid invented energy/nonpayment and disclose coverage'),dict(decision='Outage duration',choice='Explicit dates, union intervals, quarantine invalid durations',alternative='Sum logs or add 24h to negative intervals',reason='Avoid overlap double counting and unsupported repairs'),dict(decision='Capital allocation',choice='Exact DP balanced mix with four-region representation',alternative='Cash-first and reliability-first portfolios',reason='Disclose tradeoff and welfare weights; no causal claim'),dict(decision='Unverified warnings',choice='Retain with flag and conservative sensitivity',alternative='Drop every outlier',reason='Do not erase genuine operational warnings')]
    dump(OUT/'decision_log.json',log)
    dump(OUT/'data_model.json',dict(tables={
        'dim_feeder':{'grain':'One feeder','key':['feeder_id']},
        'dim_month':{'grain':'One calendar month','key':['month']},
        'dim_tariff':{'grain':'One canonical tariff','key':['tariff_category']},
        'fact_energy_month':{'grain':'One feeder and month','key':['feeder_id','month']},
        'fact_billing_tariff_month':{'grain':'One feeder/month/tariff','key':['feeder_id','month','tariff_category']},
        'fact_outage':{'grain':'One unique outage ID, valid or unknown duration','key':['outage_id']},
        'fact_feeder_month':{'grain':'One feeder/month; joined aggregates, no payment-item multiplication','key':['feeder_id','month']},
        'field_notes':{'grain':'One dated source field note','key':['source_row']}},
        relationships=[{'from':'dim_feeder.feeder_id','to':t+'.feeder_id','cardinality':'one-to-many','filter':'single'} for t in ['fact_energy_month','fact_billing_tariff_month','fact_outage','fact_feeder_month','field_notes']]+[{'from':'dim_month.month','to':t+'.month','cardinality':'one-to-many','filter':'single'} for t in ['fact_energy_month','fact_billing_tariff_month','fact_feeder_month']]+[{'from':'dim_tariff.tariff_category','to':'fact_billing_tariff_month.tariff_category','cardinality':'one-to-many','filter':'single'}],
        measures={'loss_pct':'100*SUM(unbilled_kwh)/SUM(supplied_kwh) only where valid_balance; weighted ratio, not mean percentages',
                  'collection_pct':'100*SUM(amount_paid_rs)/SUM(matched_billed_rs), matched nonmissing paid rows only',
                  'loading_pct':'100*peak_load_kw/(capacity_kva*0.9); month maximum, annual uses max',
                  'outage_hours':'Union of known positive outage intervals per feeder/month, clipped to calendar month',
                  'overload_outage_hours':'Union(all cause intervals)-Union(non-overload intervals): exclusive reducible hours',
                  'loss_change_pp':'Q4 weighted loss percent minus Q1 weighted loss percent',
                  'priority_score':'100*(.30*loss percentile+.25*noncollection percentile+.30*outage percentile+.15*loading percentile)'},
        warning='Never sum fact_energy_month after joining raw tariff billing or outage rows; aggregate to feeder/month first. Never call feeder-hours SAIDI without affected-customer data.'))

    print(json.dumps(native(dict(company=company,balanced=plans['balanced'],statistics=statistics,audit=summary,sensitivity_changes=dashboard['sensitivity']['changed_selected_feeders'])),indent=2))
    return dashboard

if __name__=='__main__':run()
