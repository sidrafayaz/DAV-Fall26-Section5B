"""Build CityLight report PDFs from the generated, verified analytics outputs.
Run with a Python environment containing ReportLab. These are authoring dependencies;
the analytics pipeline and browser application do not need ReportLab.
"""
from pathlib import Path
import json
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Circle
from reportlab.graphics import renderSVG, renderPDF

ROOT=Path(__file__).resolve().parent.parent
DOC=ROOT/'docs'; DOC.mkdir(exist_ok=True)
INK=colors.HexColor('#172f42'); BLUE=colors.HexColor('#1768db'); TEAL=colors.HexColor('#167969')
ORANGE=colors.HexColor('#a36320'); PALE=colors.HexColor('#f3f5f6'); LIGHT=colors.HexColor('#d6e0e8')
for name,file in [('Manrope','Manrope-Regular.ttf'),('ManropeBold','Manrope-Bold.ttf'),('ManropeItalic','Manrope-Regular.ttf'),('ManropeBlack','Manrope-Black.ttf')]:
    path=DOC/'fonts'/file
    pdfmetrics.registerFont(TTFont(name,str(path)))
pdfmetrics.registerFontFamily('Manrope',normal='Manrope',bold='ManropeBold',italic='ManropeItalic',boldItalic='ManropeBold')
STYLE=getSampleStyleSheet()
STYLE.add(ParagraphStyle(name='BodyCL',fontName='Manrope',fontSize=10,leading=14,textColor=INK,spaceAfter=9))
STYLE.add(ParagraphStyle(name='SmallCL',fontName='Manrope',fontSize=8.3,leading=11,textColor=INK,spaceAfter=4))
STYLE.add(ParagraphStyle(name='CaptionCL',fontName='ManropeItalic',fontSize=8,leading=10.5,textColor=INK,spaceAfter=7))
STYLE.add(ParagraphStyle(name='KickerCL',fontName='ManropeBold',fontSize=8,leading=11,textColor=BLUE,spaceAfter=10))
STYLE.add(ParagraphStyle(name='H1CL',fontName='ManropeBlack',fontSize=23,leading=26,textColor=INK,spaceAfter=14))
STYLE.add(ParagraphStyle(name='H2CL',fontName='ManropeBold',fontSize=12,leading=16,textColor=BLUE,spaceBefore=7,spaceAfter=8))
STYLE.add(ParagraphStyle(name='HeroCL',fontName='ManropeBlack',fontSize=35,leading=38,textColor=INK,spaceAfter=14))
STYLE.add(ParagraphStyle(name='BoardCL',fontName='Manrope',fontSize=9,leading=11.5,textColor=INK,spaceAfter=6))


def para(s,style='BodyCL'):
    return Paragraph(s,STYLE[style])


def table(rows,widths=None,small=True):
    formatted=[[para(escape(str(v)),'SmallCL' if small else 'BodyCL') for v in row] for row in rows]
    t=Table(formatted,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PALE),('VALIGN',(0,0),(-1,-1),'TOP'),
         ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
         ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
         ('LINEBELOW',(0,0),(-1,0),.7,BLUE),('LINEBELOW',(0,1),(-1,-1),.3,LIGHT)]))
    return t


def footer(canvas,doc):
    canvas.saveState()
    canvas.setFillColor(INK);canvas.setFont('Manrope',8)
    canvas.drawString(42,27,'CITYLIGHT  /  DAV OPEN ENDED LAB  /  24I-2513')
    canvas.drawRightString(553,27,str(doc.page))
    canvas.restoreState()


def workflow():
    d=Drawing(510,215)
    boxes=[(0,151,154,50,'RAW EVIDENCE','5 sources + field context'),
      (178,151,154,50,'AUDIT AND CONFORM','Units / aliases / timestamps'),
      (356,151,154,50,'TRUSTED TABLES','Feeder / month / event grains'),
      (0,60,154,50,'TEST AND EXPLAIN','Missingness / comparisons'),
      (178,60,154,50,'PLAN UNDER Rs 70m','Feasible low / base / high'),
      (356,60,154,50,'TWO AUDIENCES','Boardroom / citizen visual')]
    for x,y,w,h,title,subtitle in boxes:
      d.add(Rect(x,y,w,h,fillColor=PALE,strokeColor=LIGHT,strokeWidth=.6))
      d.add(Rect(x,y+h-4,w,4,fillColor=BLUE,strokeColor=None))
      d.add(String(x+9,y+29,title,fontName='ManropeBold',fontSize=8.4,fillColor=INK))
      d.add(String(x+9,y+13,subtitle,fontName='Manrope',fontSize=8,fillColor=INK))
    def arrow(x1,y1,x2,y2):
      d.add(Line(x1,y1,x2,y2,strokeColor=BLUE,strokeWidth=1))
      if x2>x1: p=[x2,y2,x2-5,y2+3,x2-5,y2-3]
      elif x2<x1:p=[x2,y2,x2+5,y2+3,x2+5,y2-3]
      else:p=[x2,y2,x2-3,y2+5,x2+3,y2+5]
      d.add(Polygon(p,fillColor=BLUE,strokeColor=BLUE))
    arrow(154,176,178,176);arrow(332,176,356,176)
    d.add(Line(433,151,433,133,strokeColor=BLUE));d.add(Line(433,133,77,133,strokeColor=BLUE));arrow(77,133,77,110)
    arrow(154,85,178,85);arrow(332,85,356,85)
    d.add(String(0,29,'SOURCE HASHES + ROW AUDIT + DECISION LOG + TESTS',fontName='ManropeBold',fontSize=8,fillColor=TEAL))
    d.add(String(0,11,'Every published number is derived from the same generated dataset.',fontName='Manrope',fontSize=8.5,fillColor=INK))
    renderSVG.drawToFile(d,str(DOC/'workflow.svg'))
    renderPDF.drawToFile(d,str(DOC/'workflow.pdf'))
    return d


def money(v,dp=1):
    return f'Rs {float(v)/1e6:,.{dp}f}m'


def num(v,dp=0): return f'{float(v):,.{dp}f}'


def create_pdf(path,story,board=False):
    doc=SimpleDocTemplate(str(path),pagesize=(595.28,841.89),leftMargin=42,rightMargin=42,
         topMargin=35 if board else 40,bottomMargin=42,
         title='CityLight recovery decision' if board else 'CityLight evidence and investment report',author='24I-2513')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)



# Vector charts remain crisp in the exported report and use honest, labeled scales.
def scatter_chart(rows,xkey,ykey,xlabel,ylabel,width=510,height=205):
    import math
    valid=[r for r in rows if isinstance(r.get(xkey),(int,float)) and isinstance(r.get(ykey),(int,float)) and math.isfinite(r[xkey]) and math.isfinite(r[ykey])]
    d=Drawing(width,height)
    if not valid:return d
    left,bottom=48,38;plotw=width-65;ploth=height-58
    xmin=min(0,min(r[xkey] for r in valid));xmax=max(r[xkey] for r in valid)*1.08 or 1
    ymin=min(0,min(r[ykey] for r in valid));ymax=max(r[ykey] for r in valid)*1.08 or 1
    region_colors={'Central':BLUE,'Industrial':ORANGE,'Suburban':TEAL,'Rural':colors.HexColor('#9361b1')}
    for j in range(5):
      x=left+plotw*j/4;y=bottom+ploth*j/4
      d.add(Line(x,bottom,x,bottom+ploth,strokeColor=LIGHT,strokeWidth=.35))
      d.add(Line(left,y,left+plotw,y,strokeColor=LIGHT,strokeWidth=.35))
      d.add(String(x,bottom-14,f'{xmin+(xmax-xmin)*j/4:.1f}',fontName='Manrope',fontSize=7.5,textAnchor='middle',fillColor=INK))
      d.add(String(left-6,y-2,f'{ymin+(ymax-ymin)*j/4:.1f}',fontName='Manrope',fontSize=7.5,textAnchor='end',fillColor=INK))
    for r in valid:
      x=left+(r[xkey]-xmin)/(xmax-xmin)*plotw;y=bottom+(r[ykey]-ymin)/(ymax-ymin)*ploth
      d.add(Circle(x,y,3.2,fillColor=region_colors.get(r.get('region'),BLUE),strokeColor=colors.white,strokeWidth=.6))
    d.add(String(left+plotw/2,6,xlabel,fontName='ManropeBold',fontSize=8,textAnchor='middle',fillColor=INK))
    d.add(String(left, height-9,ylabel,fontName='ManropeBold',fontSize=8,fillColor=INK))
    return d


def budget_chart(regions,width=510,height=150):
    d=Drawing(width,height);left=95;rowh=28;maxvalue=max((r.get('spend_rs',0) for r in regions),default=1) or 1
    for i,r in enumerate(regions):
      y=height-30-i*rowh
      d.add(String(left-8,y+5,str(r['region']),fontName='Manrope',fontSize=9,textAnchor='end',fillColor=INK))
      barw=(width-left-95)*r.get('spend_rs',0)/maxvalue
      d.add(Rect(left,y,barw,17,fillColor=BLUE,strokeColor=None))
      d.add(String(left+barw+7,y+5,money(r.get('spend_rs',0)),fontName='ManropeBold',fontSize=9,fillColor=INK))
    return d


def main():
    d=json.loads((ROOT/'output/dashboard.json').read_text())
    c=d['company'];a=d['audit'];plan=d['plans']['balanced'];sels=plan['selections'];b=plan['benefits']
    revision=d['revision'];before=revision['before'];oldplan=before['plan'];oldcompany=before['company']
    budget=d['meta']['budget_m'];rural=next(x for x in d['regions'] if x['name']=='Rural')
    oldrural=next(x for x in before['regions'] if x['name']=='Rural')
    left_names=', '.join(x['feeder_name'].replace(' Feeder','') for x in revision['left'])
    assert plan['cost_m']<=70 and len({x['region'] for x in sels})==4
    assert revision['memo']['corrected_rows']==40
    fs=d['feeders'];fmap={f['id']:f for f in fs};regions=d['regions'];stats=d['statistics']
    names={'smart':'Smart metering','community':'Community recovery','transformer':'Transformer upgrade','cabling':'Anti-theft cabling'}
    story=[]
    def add(s,style='BodyCL'):story.append(para(s,style))
    def h(s):add(s,'H2CL')
    def page(s):
      if story:story.append(PageBreak())
      add('CITYLIGHT  /  EVIDENCE AND INVESTMENT','KickerCL');add(s,'H1CL')
    add('24I-2513  /  DATA ANALYSIS AND VISUALIZATION  /  OPEN ENDED LAB','KickerCL')
    add('CityLight<br/>Recovery evidence','HeroCL')
    add('The revised Rs 70 million decision across 40 feeders','H2CL')
    add('The Emergency Board Memo cuts the budget from Rs 100m to Rs 70m and confirms a Rural meter fault. After correcting the evidence, the recommended plan funds 12 feeders: two transformer upgrades, two smart-metering deployments and eight community recovery programmes. All four regions still receive an improvement.')
    story.append(table([['Observed company condition','2025 evidence'],['Unbilled share of coherent energy balances',f"{c['loss_pct']:.2f}%"],['Collection on matched known-payment records',f"{c['collection_pct']:.2f}%"],['Observed feeder outage hours',f"{num(c['outage_hours'],1)} h; {c['unknown_outage_count']} durations unknown"],['Recommended modeled base-case gross cash',money(b['base']['cash_rs'],2)],['Recommended modeled base-case outage reduction',f"{num(b['base']['outage_hours'],2)} feeder-hours"]],[305,205]))
    add(f"Using corrected, matching records gives {c['loss_pct']:.2f}% unbilled energy and {c['collection_pct']:.2f}% collection, so CityLight still needs to address both energy billing and unpaid bills.")
    add('These are supplied synthetic data for calendar year 2025. Benefits are scenarios from the lab brief, not observed outcomes or causal estimates. No cabling is selected, so this portfolio claims <b>no reduction in unbilled energy</b>; the energy-loss problem remains a material trade-off.','SmallCL')
    story.append(Spacer(1,9));story.append(workflow())
    add('Combining the five raw sources by feeder and month gives one checked dataset for 40 feeders, so the revised recommendation and both web views use the same evidence.','CaptionCL')

    page('What the emergency memo changes')
    add('The lender withdrew Rs 30m, and each region must receive an improvement. Rural supplied energy for September-December 2025 was recorded as actual × 1.14, so divide only supplied energy by 1.14. Billing, money, loading and outages stay unchanged.')
    story.append(table([['Measure','Original / Rs 100m plan','Corrected / Rs 70m plan'],
       ['Company unbilled share',f"{oldcompany['loss_pct']:.2f}%",f"{c['loss_pct']:.2f}%"],
       ['Rural unbilled share',f"{oldrural['loss_pct']:.2f}%",f"{rural['loss_pct']:.2f}%"],
       ['Selected feeders',len(oldplan['selections']),len(sels)],
       ['Base modeled gross cash',money(oldplan['benefits']['base']['cash_rs'],2),money(b['base']['cash_rs'],2)],
       ['Base outage hours avoided',num(oldplan['benefits']['base']['outage_hours'],2),num(b['base']['outage_hours'],2)]],[180,165,165]))
    add(f"Dividing the 40 affected readings by 1.14 changes company loss from {oldcompany['loss_pct']:.2f}% to {c['loss_pct']:.2f}%, so this fall is a measurement correction, not evidence that service or payment behaviour improved.")
    change_rows=[['Change','Feeder names','Reason and consequence'],
       ['Entered','None','No feeder is newly selected under the revised rule.'],
       ['Left',left_names,'The tighter budget removes six community programmes; these feeders still have documented needs.'],
       ['Changed action','Stonebridge','Transformer upgrade becomes community recovery: some payment recovery remains, but the planned reliability upgrade is deferred.']]
    story.append(table(change_rows,[78,190,242]))
    add('Re-optimizing after the Rs 30m cut removes six feeders and downgrades Stonebridge, so the company must explain deferred help rather than suggest these areas stopped needing it.')
    h('Separate the budget cut from the corrected reading')
    add('Optimizing the uncorrected data at Rs 70m chooses the same bundles as the corrected Rs 70m run. Under this rule, the budget cut explains the roster change; the meter correction changes losses and priority scores, but not the selected bundles.')
    h('Who loses planned support')
    story.append(table([['Region','Original spend','Revised spend','Change'],*[[x['region'],f"Rs {x['before_spend_m']}m",f"Rs {x['after_spend_m']}m",f"Rs {x['spend_change_m']}m"] for x in revision['disadvantaged']]],[135,125,125,125]))
    add('Comparing the allocations shows Rural loses Rs 21m, Suburban Rs 6m and Central Rs 3m, so a lower Rural loss percentage must not be used to dismiss the largest loss of planned investment.')
    add('Tell deferred communities what changed and when it will be reviewed. Preserve safety maintenance and explain that a meter fault does not erase their needs.','SmallCL')

    page('What was changed and what was preserved')
    add(f"The audit records {num(a['audit_actions'])} actions affecting {num(a['affected_source_rows'])} source rows. Actions are not unique records: a row can have a name normalization, a unit conversion and a warning. Raw evidence is preserved; the audit stores source row, field, original value, replacement and reason.")
    story.append(table([['Source','Raw rows','Duplicate extras','Retained rows'],*[[r['table'],r['raw_rows'],r['exact_duplicate_rows_removed'],r['retained_rows']] for r in a['reconciliation']]],[205,80,105,120]))
    add('Removing only the 97 exact duplicate copies leaves 480 energy, 1,080 billing and 1,820 outage records, so every retained record still has a traceable source.')
    add('The 40-row feeder register and eight field notes are also retained. All three fact-source reconciliations have zero unexplained rows. Value-level exclusions leave the source row in the trusted export with an explicit validity flag.','SmallCL')
    story.append(table([['Issue and affected count','Defensible treatment'],['40 confirmed Rural meter corrections','Divide supplied kWh by 1.14 for September-December only. Preserve original values and leave billing, payment, peak load and outage fields unchanged.'],['40 capacity conversions; 35 energy and 18 peak-load conversions','Canonical kVA, kWh and kW. MVA, MWh and MW multiply by 1,000; the source unit stays traceable.'],['293 feeder-name normalizations; 20 tariff-label normalizations','Join through register IDs; case, whitespace, Fdr and documented July renames cannot create new feeders.'],['364 slash-date normalizations','Parse DD/MM/YYYY explicitly. Do not guess an American date format.'],['28 unknown energy/load/payment fields; 2 negative physical values','No imputation. Unknown/invalid fields are excluded only from measures requiring them; missing payment is never nonpayment.'],['5 incoherent energy balances; 1 partial-meter month','Keep evidence, make the loss comparison unavailable. Do not invent supply or clip a negative balance to zero.'],['45 invalid or unknown outage durations','Retain outage counts. Exclude unknown or backward intervals from hours; do not add 24 hours without evidence.'],['9 repeated readings, 1 unverified grid reading, 8 long outages','Retain as warnings or genuine extremes. Repeat/unverified readings receive a separate sensitivity analysis.']],[208,302]))
    add('Keeping warnings while excluding invalid durations leaves 45 outages with unknown lengths, so the 2,725.5 observed hours are a lower bound rather than a complete total.')
    h('Field evidence changes interpretation')
    add('Dry Port in May has documented partial-month supply after a meter replacement; comparing it with a full billing month is invalid. Lakeside has manual readings and repeated values, so repetition is a verification warning. Cement has a plant-maintenance note, so an unusual month is not automatically an error. The original Canal October warning remains documented; the memo now confirms a Rural meter fault, so its supplied energy receives the same specified correction. Old Bazaar and Maple inspection remarks motivate follow-up; they do not establish that all unbilled energy, or an entire neighbourhood, is theft.')

    page('One trusted model with explicit denominators')
    add('Feeder ID connects the tables, and a calendar connects their twelve months. The register has one row per feeder; energy has one row per feeder-month; billing has one row per feeder-month and tariff; outages have one row per event. We total each source by feeder and month before combining it, so a feeder with many bills or outages does not have its energy or money counted repeatedly.')
    story.append(table([['Engineered measure','Definition and interpretation'],['Unbilled kWh and loss percentage','On coherent matched months: supplied minus billed; 100 × total unbilled / matching supplied. Missing or partial balances are excluded from both terms.'],['Collection and non-collection percentage','100 × known paid / billed on the same known-payment records. Non-collection = 100 minus this ratio. Missing paid is not a zero.'],['Observed payment gap','Sum max(billed minus paid, 0) per known tariff-month. This is not verified aged receivables or a cash-flow statement.'],['Union outage hours and count','Union valid event intervals per feeder, split at month boundaries. Concurrent events count once in hours; unknown durations remain in counts.'],['Exclusive overload outage hours','Union(all valid causes) minus union(non-overload causes). Removing an overload event cannot restore service still interrupted by another cause.'],['Peak loading and overload-month count','100 × peak kW / (capacity kVA × 0.9); count months above 100%. A peak is not sustained loading.'],['Change over time','Q4 weighted loss percentage minus Q1 weighted loss percentage, in percentage points, with coherent matched observations.'],['Data coverage and warning flags','Valid energy-month count, known-payment coverage, unknown outage count and specific field-note warnings accompany every feeder.'],['Overall priority score','Percentile ranks: 30% loss, 25% non-collection, 30% outage hours and 15% peak loading. A triage aid, not an accusation or the portfolio objective.']],[170,340]))
    add(f"Using the same {sum(f['energy_valid_months'] for f in fs)} valid feeder-month energy balances before and after correction makes the loss comparison consistent rather than dropping extra observations to improve the result.")
    h('Ratios answer different questions')
    add(f"Company collection is {c['collection_pct']:.2f}% on matched known-payment billing. It is not total paid divided by every bill, because the latter would treat missing payment observations as if no cash had been received. Likewise, observed matched energy totals are not extrapolated to replace missing months. A coverage flag must travel with a percentage.")
    h('Tool choices')
    add('Python and pandas give deterministic, reviewable cleaning and aggregation; NumPy and SciPy provide seeded resampling and feeder-level association tests. Static HTML, CSS and JavaScript/SVG provide offline linked interaction without an account or server dependency. A related-table semantic model and calculated measures document filter context. ReportLab produces vector PDF figures directly from the same results.')

    page('The problem is not the same everywhere')
    top=sorted(fs,key=lambda f:f['priority_score'],reverse=True)[:5]
    story.append(table([['Feeder','Loss %','Collection %','Outage h','Peak load %'],*[[f['name'],f"{f['loss_pct']:.1f}",f"{f['collection_pct']:.1f}",f"{f['outage_hours']:.1f}",f"{f['loading_pct']:.1f}"] for f in top]],[165,80,90,85,90]))
    add(f"Ranking the corrected feeder scores puts {top[0]['name']} first; its {top[0]['loss_pct']:.1f}% loss and {top[0]['outage_hours']:.1f} outage hours show why it needs attention to both money and service.")
    add('Stonebridge also combines high losses, weaker collection and long outages. Brick Kiln has the most observed outage hours. Pinewood has weak collection even though its peak load stays below rated capacity. These feeders need different responses.')
    add('Old Bazaar has the largest loss percentage at 35.23%, but only 57.15 observed outage hours and 85.19% peak loading. Dry Port has 114.72% peak loading and 103.98 outage hours, despite a much lower 12.74% coherent energy-loss rate. Meadow and Library have the largest observed payment gaps, both about Rs 32.1m, making targeted collection interventions plausible even though they are not the highest overall-priority feeders.')
    h('Regional averages hide feeder dispersion')
    story.append(table([['Region','Energy-weighted loss %','Mean feeder loss %','Feeder range %'],*[[r['name'],f"{r['loss_pct']:.2f}",f"{r['mean_feeder_loss_pct']:.2f}",f"{r['min_feeder_loss_pct']:.2f} to {r['max_feeder_loss_pct']:.2f}"] for r in regions]],[112,140,130,128]))
    add('Weighting losses by supplied energy gives Central 16.78%, but its highest-loss feeder reaches 35.23%, so a regional average must not hide local problems.')
    add(f"Corrected Rural feeder losses range from {rural['min_feeder_loss_pct']:.2f}% to {rural['max_feeder_loss_pct']:.2f}%, despite a regional total of {rural['loss_pct']:.2f}%. Calling every feeder in a region high-loss would misdescribe some communities. The weighted figure measures the share of regional energy; the simple mean describes the average feeder. They answer different questions.")
    h('Fair comparison requires scale and context')
    add('Industrial feeders serve fewer registered consumers but carry large energy and financial volumes. Absolute loss, loss percentage, customer exposure and cash gap answer different questions. The boardroom exposes both scale and rates; the citizen atlas keeps consumer count visible and uses common chart scales. No region, tariff or household group is assigned a wrongdoing label.')
    add('A feeder can remain unfunded despite a high priority score because the portfolio chooses a combination of actions under a finite budget. Marginal intervention benefit, cost and region coverage determine that combination; the score is not a promise of entitlement.')

    page('Association is evidence for investigation')
    plotfs=[{**f,'noncollection_pct':100-f['collection_pct']} for f in fs]
    for i,s in enumerate(stats):
      h(s['label'])
      story.append(scatter_chart(plotfs,s['x'],s['y'], 'Peak loading (%)' if i==0 else 'Unbilled energy (%)', 'Observed outage hours' if i==0 else 'Non-collection (%)',height=150))
      if i==0:
        add(f"Ranking the 40 feeders gives a correlation of {s['spearman_rho']:.3f}: higher peak loading usually goes with more outage hours, so overloaded feeders deserve closer engineering checks.")
      else:
        add(f"Comparing corrected feeder loss and non-collection rates gives a correlation of {s['spearman_rho']:.3f}, so teams should investigate these overlapping problems together without assuming that one causes the other.")
      add(f"n = {s['n']} feeders; Spearman rho = {s['spearman_rho']:.3f}; seeded bootstrap 95% interval [{s['bootstrap_ci95'][0]:.3f}, {s['bootstrap_ci95'][1]:.3f}]; permutation p = {s['permutation_p']:.6f}; two-test Bonferroni p = {s['bonferroni_p']:.6f}.",'SmallCL')
    add('Point colours: Central cobalt, Industrial orange, Suburban teal, Rural purple. Axes include zero. These are annual feeder summaries, not 480 independent monthly observations.','CaptionCL')
    h('What the tests establish')
    add('Both links are positive within each region as well as across the company, so region alone does not explain the pattern. However, each region has only ten feeders. Weather, consumer mix, maintenance and poor readings may still affect both measures.')
    add('These tests describe this synthetic dataset; they do not prove that overload caused an outage or non-payment caused losses. The 45-70% transformer effect comes from the brief, not the graph. To test a real improvement, record when the work happens and compare similar periods or a suitable untreated group.')

    page('Define best before optimizing the budget')
    add('The recommended decision rule balances solvency with service. The additive objective puts 50% weight on modeled gross cash recovery, 40% on avoided full-feeder consumer exposure and 10% on consumer-weighted need. Components are normalized to the largest single-feeder potential; these weights are explicit governance choices, not statistically learned preferences. All four regions must receive at least one selected feeder.')
    story.append(table([['Option','Cost per feeder','Low / base / high effect'],['Anti-theft cabling','Rs 12m','30 / 40 / 50% of coherent unbilled energy'],['Transformer upgrade','Rs 15m','45 / 57.5 / 70% of exclusive overload hours'],['Smart metering','Rs 8m','35 / 47.5 / 60% of observed payment gap'],['Community recovery','Rs 3m','10 / 17.5 / 25% of observed payment gap']],[170,110,230]))
    add('The brief prices community recovery at Rs 3m and a transformer upgrade at Rs 15m per feeder, so the same budget cannot buy every type of help everywhere.')
    add('A feeder can receive several options, but not both smart metering and community recovery. The code checks feasible combinations in million-rupee budget steps and keeps the best combination for the stated score. This is exact multiple-choice dynamic programming: it finds the best answer to the chosen rule, not the only reasonable definition of best.')
    h('Benefits are kept in compatible units')
    add('Cabling cash equals recovered unbilled kWh times the observed collected rupees per billed kWh in complete matched months. This assumes regularized energy becomes collectible; it is not proof of theft or net profit. Smart/community recovery applies only to the existing observed payment gap, without crediting another recovery uplift on the newly regularized energy. Transformer benefits are non-cash: reduced exclusive overload outage hours, multiplied by registered consumers only for an exposure proxy.')
    story.append(table([['Balanced portfolio','Low','Base','High'],['Modeled gross cash',money(b['low']['cash_rs'],2),money(b['base']['cash_rs'],2),money(b['high']['cash_rs'],2)],['Feeder outage hours avoided',num(b['low']['outage_hours'],2),num(b['base']['outage_hours'],2),num(b['high']['outage_hours'],2)],['Consumer exposure hours avoided',num(b['low']['customer_outage_hours']),num(b['base']['customer_outage_hours']),num(b['high']['customer_outage_hours'])],['Conditional simple payback, years',num(b['low']['payback_years'],2),num(b['base']['payback_years'],2),num(b['high']['payback_years'],2)]],[200,103,104,103]))
    add(f"Applying the brief's low-to-high effects gives {money(b['low']['cash_rs'],2)} to {money(b['high']['cash_rs'],2)} gross recovery and {b['low']['outage_hours']:.2f} to {b['high']['outage_hours']:.2f} avoided outage hours, so the board should plan for a range rather than rely on the base case alone.")
    add(f"Simple payback divides the Rs {plan['cost_m']}m cost by modeled yearly gross cash, giving {b['base']['payback_years']:.2f} years in the base case. That only makes sense if a similar avoidable payment gap recurs each year. Old bills can be collected only once. The data omit ongoing costs, discounts, procurement costs, delays and taxes, so this is not a profit forecast or guaranteed repayment date. Low and high effects come from the brief; they are not statistical confidence limits.")

    page('The selected Rs 70 million portfolio')
    add('Two transformer upgrades cost Rs 30m; smart metering costs Rs 16m; eight community programmes cost Rs 24m. Total Rs 70m, no reserve. Every region has at least one improvement and every action has a traceable source measure. No feeder combines smart and community recovery. The following names use the register identity.')
    selection_rows=[['Feeder','Region','Action','Cost','Evidence for selection']]
    for s in sels:
      selection_rows.append([s['feeder_name'].replace(' Feeder',''),s['region'],', '.join(names[o] for o in s['options']),f"Rs {s['cost_m']}m",s['reason']])
    story.append(table(selection_rows,[101,67,105,54,183]))
    add('Adding these 12 allocations spends all Rs 70m, with no reserve and no cabling, so the board must accept that this plan does not reduce unbilled energy.')
    h('What remains unfunded')
    add('No anti-theft cabling is funded: the selected portfolio has zero modeled kWh recovery. This is a real sacrifice, not a hidden success. High-loss feeders such as Old Bazaar and Maple still warrant meter and network investigation. Brick Kiln, despite its high outage hours, does not receive a transformer in this combination because the objective values marginal full-feeder exposure reduction and cash under a binding budget. Being unfunded is not evidence that a feeder does not need help.','SmallCL')

    page('The rejected alternatives and fairness tradeoff')
    alternatives=[['Strategy','Spend','Base gross cash','Outage h avoided','Conditional payback']]
    for key in ('balanced','finance','reliability'):
      q=d['plans'][key];v=q['benefits']['base']
      alternatives.append([q['name'],f"Rs {q['cost_m']}m",money(v['cash_rs'],2),num(v['outage_hours'],2),num(v['payback_years'],2)+' y'])
    story.append(table(alternatives,[113,73,115,104,105]))
    add(f"Within the Rs 70m limit, cash first models {money(d['plans']['finance']['benefits']['base']['cash_rs'],2)} recovery but no avoided outage hours, so the balanced plan gives up some cash to protect service.")
    add(f"That trade-off is about {money(d['plans']['finance']['benefits']['base']['cash_rs']-b['base']['cash_rs'],1)} of base-case gross cash. Reliability first avoids more outage hours but models less cash. All three satisfy the four-region rule. The revised plan's shorter conditional payback does not mean a better service outcome: its smaller investment avoids fewer hours than the original plan.")
    h('Representation is not proof of fairness')
    story.append(table([['Region','Spend','Consumer share','Spend / consumer share'],*[[r['region'],f"Rs {r['spend_m']}m",f"{r['consumer_share_pct']:.2f}%",f"{r['spend_to_consumer_share']:.2f}×"] for r in plan['fairness']]],[115,100,140,155]))
    add(f"Comparing shares gives Rural {next(x['spend_share_pct'] for x in plan['fairness'] if x['region']=='Rural'):.2f}% of selected spending for {next(x['consumer_share_pct'] for x in plan['fairness'] if x['region']=='Rural'):.2f}% of consumers, so this is a need-led allocation rather than equal spending per person.")
    add('The chosen score gives more weight to Rural\'s reliability problems; Industrial receives Rs 3m. The files contain no income, household vulnerability or actual affected-customer counts, so the model cannot prove that this is fair for every community. People affected by the decision still need a voice.')
    h('What happens when evidence changes')
    add('The conservative sensitivity removes repeated-reading and unverified-grid-warning months from cabling potential, then reruns the same constrained optimization. The selected feeders do not change. This result is mechanically unsurprising because the baseline selects no cabling; it is not broad proof of robustness to payment or outage errors. Changes in missing payment values, affected-customer counts, option costs or objective weights may change the decision.')
    add('Before procurement, verify the payment gaps at Library and Meadow, validate the two selected transformer diagnoses and resolve the largest missing-duration cases. Release implementation in measured stages: confirm the baseline, record deployment dates, then compare matched periods while tracking coverage and confounders. New corrected CSVs can be rerun through the same pipeline; retain the prior output and decision log so revisions are explainable.')

    page('The decision system and the public explanation')
    h('Boardroom: understand the decision in thirty seconds')
    add('Persistent navy navigation separates the Boardroom, Public atlas and Evidence workspaces. A compact white workdesk surfaces company losses, payment recovery, outage burden and budget. Board members can switch between the recommended, cash-first and reliability-first portfolios, choose region and feeder, and move effectiveness from low to high. Current/Expected conditions are visibly distinguished as observed versus modeled. The contextual feeder-detail drawer keeps the selected feeder beside its source measures and links an action to its payment gap or exclusive overload hours; a missing measure remains missing.')
    h('Citizens: compare forty feeders without assigning blame')
    add('The public atlas displays every feeder on common loss, payment, reliability and consumer-count dimensions. Region, name and funded-status filters change the visible set. Selecting a feeder updates its monthly history and intervention explanation. Current/Expected changes animate the scenario comparison, while reduced-motion preferences are respected. The constellation is an analytical layout, not invented geography.')
    add('JavaScript controls SVG elements and their state, linking selection, filtering and scenario updates. The application bundles data and fonts locally, so opening web/index.html works offline. The related-table model and measures document how feeder and month filters propagate to facts; an optional local server supports ordinary browser use without a cloud account.')
    h('Verification and reproducibility')
    add('Run pipeline.py to regenerate cleaned exports, company and feeder features, audit and source manifests, investment portfolios, scenarios and the browser data bundle. The supplied notebook preserves the analytical sequence with outputs. Assertions and focused tests check grain, source reconciliation, unit conversion, interval union logic, budget feasibility, smart/community exclusion and consistent scenario bounds. Browser verification covers the responsive layouts and the actual filter, selection and scenario interactions.')
    h('Decision limits and a question the data cannot answer')
    add('Unknown durations make observed hours a lower bound. A full-feeder customer-exposure proxy is not measured SAIDI because affected-customer counts are absent. Monetary recovery is gross and conditional; field efficacy and delivery costs are not estimated from these records. The unasked question is critical: <b>how much of each feeder\'s unbilled energy is technical loss, meter error, billing timing or unauthorized use?</b> These files cannot identify that decomposition or justify blaming a community.')
    h('Sources and delivered evidence')
    add('Primary sources: Open Ended Lab.docx, Open_Ended_Lab_Memo.docx and CityLight_student_data.zip supplied for the DAV open-ended lab; data_dictionary.txt explicitly identifies synthetic calendar-year 2025 data and power factor 0.9. No external electricity statistics, maps or invented operating results are used. Refer to output/dashboard.json for the shared figures, output/audit_log.csv for row decisions, data/processed/ for trusted tables, output/decision_log.json for the computed decision record and model/ for relationships and measures.','SmallCL')
    create_pdf(DOC/'24I-2513_DAV_OEL_Report.pdf',story)

    # Strict one-page recommendation, with all selected feeder names named in compact action groups.
    board=[]
    def bp(s,style='BoardCL'):board.append(para(s,style))
    bp('24I-2513  /  CITYLIGHT BOARD RECOMMENDATION  /  SYNTHETIC 2025','KickerCL')
    bp('Approve the revised Rs 70m plan','H1CL')
    bp('Under the Emergency Board Memo, fund payment recovery and two reliability upgrades across all four regions. Corrected Rural supplied energy changes the evidence; a Rs 30m funding loss changes what can be delivered. Benefits below are modeled, not guaranteed.')
    grouped=[]
    for option in ('transformer','smart','community'):
      group=[s for s in sels if option in s['options']]
      grouped.append([names[option],'; '.join(s['feeder_name'].replace(' Feeder','') for s in group),f"Rs {sum(s['cost_m'] for s in group)}m"])
    board.append(table([['Action','Selected feeders','Spend'],*grouped],[110,332,68]))
    bp('Adding all 12 feeder allocations uses Rs 70m exactly, so any cost overrun would require cutting or delaying another action.')
    bp('Each named transformer costs Rs 15m, smart deployment Rs 8m and community programme Rs 3m; there is no reserve.','SmallCL')
    board.append(table([['Modeled result','Low','Base','High'],['Gross cash recovery',money(b['low']['cash_rs'],2),money(b['base']['cash_rs'],2),money(b['high']['cash_rs'],2)],['Feeder outage hours avoided',num(b['low']['outage_hours'],2),num(b['base']['outage_hours'],2),num(b['high']['outage_hours'],2)],['Conditional simple payback',f"{b['low']['payback_years']:.2f} y",f"{b['base']['payback_years']:.2f} y",f"{b['high']['payback_years']:.2f} y"]],[200,103,104,103]))
    bp(f"Using the brief's effect ranges gives {money(b['low']['cash_rs'],2)} to {money(b['high']['cash_rs'],2)} gross recovery and {b['low']['outage_hours']:.2f} to {b['high']['outage_hours']:.2f} fewer outage hours, so the board should not rely on the base case alone.")
    bp(f"<b>Corrected evidence.</b> Dividing 40 Rural September-December supplied readings by 1.14 changes company loss from {oldcompany['loss_pct']:.2f}% to {c['loss_pct']:.2f}% and Rural loss from {oldrural['loss_pct']:.2f}% to {rural['loss_pct']:.2f}%; this is a meter correction, not improved service. Other record types are unchanged.")
    bp(f"<b>Who is deferred.</b> No feeder enters. {left_names} leave the plan; Stonebridge changes from a transformer upgrade to community recovery. The budget-only check gives the same selection, so the lower budget explains these changes under this decision rule.")
    bp('<b>Why this allocation.</b> The rule weighs cash 50%, consumer exposure 40% and consumer-weighted need 10%, with every region represented. Spend is Rural Rs 36m, Central Rs 17m, Suburban Rs 14m and Industrial Rs 3m. Rural loses the most planned support: Rs 21m. Explain deferments, maintain safety work and give a review date; do not blame communities for a meter fault.')
    bp(f"<b>Rejected alternative.</b> Cash first models {money(d['plans']['finance']['benefits']['base']['cash_rs'],2)} cash but no outage reduction. Reliability first avoids {d['plans']['reliability']['benefits']['base']['outage_hours']:.2f} hours but models only {money(d['plans']['reliability']['benefits']['base']['cash_rs'],2)} cash. Both satisfy the four-region rule; the balanced plan protects cash and service together.")
    bp('<b>Main risks.</b> No cabling is selected, so no unbilled-energy reduction is claimed. The 45 unknown outage durations make reliability a lower bound. Effects are supplied ranges; payment gaps are not audited aged debt. Gross payback assumes a comparable annual avoidable gap recurs, excludes costs and must not repeatedly count the same arrears.')
    bp('<b>Before release.</b> Verify Library/Meadow payment gaps and the two transformer diagnoses, then record deployment dates and outcomes. Re-run the same audit when better evidence arrives.')
    bp('<b>Unanswered question.</b> What share of unbilled energy is technical loss, meter error, billing timing or unauthorized use? The supplied records cannot separate these causes.')
    create_pdf(DOC/'24I-2513_Board_Recommendation.pdf',board,board=True)
    # Human-readable log complements the machine-readable analytics decisions.
    decisions=[
      'CITYLIGHT DECISION LOG — 24I-2513',
      'Dataset: supplied synthetic CityLight records, calendar year2025. This log is regenerated from the same dashboard as the PDFs.',
      'D0 Emergency memo: budget100m becomes70m; every region must receive an improvement; divide Rural supplied kWh September-December2025 by1.14 only. Retain original evidence and compare original/revised decisions.',
      'D1 Preserve raw evidence and record before/after values, source row and reason for every change. Never fill missing payments or outage durations with zero.',
      'D2 Use register IDs and documented aliases; convert units to kWh/kW/kVA. Matched coherent coverage controls ratios. Do not invent meter replacements or timestamp repairs.',
      'D3 Union overlapping outage intervals; only exclusive overload time can be reduced by a modeled transformer intervention. Customer exposure assumes full feeder interruption, not observed SAIDI.',
      'D4 Use feeder-level rank correlations and resampling; association does not identify intervention effects or justify accusations.',
      'D5 Choose balanced stakeholder weights50/40/10 and require representation of all regions. This is a disclosed governance judgment, not an objective definition of fairness.',
      'D6 Optimize feasible feeder bundles under the revised Rs70m budget; prohibit smart plus community on one feeder. Benefits retain distinct cash/kWh/service units and low/base/high ranges.',
      f"D7 Select {len(sels)} feeders, cost Rs{plan['cost_m']}m. Base modeled gross cash {money(b['base']['cash_rs'],2)} and feeder-hours {b['base']['outage_hours']:.2f}. No cabling means no modeled energy-loss reduction.",
      'D8 Reject cash-first as the sole answer because it has no modeled reliability gain. Reject reliability-first as the sole answer because of its cash shortfall; all revised strategies meet the four-region condition.',
      f"D8a No entrants; deferred feeders: {left_names}. Stonebridge changes transformer to community recovery. Explain lost funding and give a review date; the meter correction is not an observed service gain.",
      'D9 The warning-month cabling sensitivity leaves the selection unchanged; this does not establish robustness to payment, outage, efficacy or value-weight changes.',
      'D10 Procurement should follow verification of payment gaps and transformer diagnoses. New source evidence triggers the same pipeline and explicit comparison with the saved plan.',
      'D11 Data cannot decompose unbilled energy into technical, meter, timing and unauthorized-use causes. Public wording preserves this limitation.'
    ]
    (DOC/'decision_log.txt').write_text('\n\n'.join(decisions)+'\n')
    notes=DOC/'REPORT_NOTES.txt'
    if notes.exists(): notes.unlink()
    print('Created report and board recommendation from output/dashboard.json')

if __name__=='__main__': main()
