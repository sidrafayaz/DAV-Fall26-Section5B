"""Rebuild the PDF from the executed notebook's prompt log and figures."""
from pathlib import Path
import json
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader

ROOT=Path(__file__).resolve().parent
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyLab',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=9))
styles.add(ParagraphStyle(name='SmallLab',fontName='Helvetica',fontSize=9,leading=12,spaceAfter=7))
styles['Title'].fontName='Helvetica-Bold';styles['Title'].fontSize=23;styles['Title'].leading=28
styles['Heading1'].fontSize=17;styles['Heading1'].leading=21;styles['Heading1'].spaceAfter=14
styles['Heading2'].fontSize=11;styles['Heading2'].leading=14;styles['Heading2'].spaceBefore=10
story=[]
def clean(s):
 return str(s).replace('–','-').replace('—','-').replace('−','-').replace('’',"'").replace('≤','<=').replace('→','to')
def p(s,style='BodyLab'): story.append(Paragraph(escape(clean(s)),styles[style]))
def heading(s):story.append(Paragraph(escape(s),styles['Heading2']))
def chart(name,width=470):
 path=ROOT/'figures'/name;w,h=ImageReader(str(path)).getSize();story.append(Image(str(path),width=width,height=width*h/w));story.append(Spacer(1,12))
def table(frame):
 rows=[list(map(str,frame.columns))]+[[clean(x) for x in row] for row in frame.itertuples(index=False,name=None)]
 rows=[[Paragraph(escape(x),styles['SmallLab']) for x in row] for row in rows]
 t=Table(rows,repeatRows=1,hAlign='LEFT',colWidths=[480/len(frame.columns)]*len(frame.columns))
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7edf2')),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.6,colors.grey),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f5f7f9')])]))
 story.append(t);story.append(Spacer(1,12))
log=json.loads((ROOT/'prompt_log.json').read_text())
story.append(Paragraph('Lab 12 Hospital Wait Analysis',styles['Title']))
p('Muhammad Umar Nadeem | 24I-2513 | DS-B')
p('Data Analysis and Visualization | Verification report and prompt log')
heading('Question and main finding')
p('Site A introduced a new triage system on 1 July 2025; Site B retained the old system. The unadjusted difference-in-differences is -6.30 minutes (bootstrap 95% interval -10.96 to -1.87). After department and triage adjustment, it is -4.07 minutes (HC3 95% interval -7.60 to -0.54). This is a comparative association, not proof that the system caused shorter waits.')
heading('Data and analysis contract')
p('Source: hospital_wait_times.csv, supplied with Lab Manual 12 in Downloads. The unchanged file contains 4,225 rows and 10 columns. Remove 25 identical duplicates and quarantine 31 unique records with impossible ages, negative waits or suspected 999-minute sentinel values: the primary cohort has 4,169 visits. Preserve plausible long waits and missing satisfaction scores.')
p('Parse ISO and explicit day/month/year dates; normalize department labels; use pre-July versus 1 July onward. The 999-minute code is unconfirmed, so a sensitivity analysis includes it. Both sites are observed over 2025 only. Negative changes indicate reductions in waiting time.')
heading('Prompt-log provenance')
p('The supplied manual contains one original prompt per task despite referring to separate Analyst and Student prompts. Each original prompt below is followed by an assistant first-pass response, verification answers, a corrected prompt and an assistant corrected response produced during this completion. These are not historical chat transcripts or independently authored human answers. Numerical responses are grounded in the executed notebook; no fabricated external model sessions are claimed.')
heading('Reproduction and files')
p('The companion 24I-2513_DS-B_Lab12.ipynb includes all calculations, displayed tables, charts and checks. Its HTML export is an offline preview. The PDF includes all eight prompt-log entries followed by supporting figures and tables. requirements.txt and README_Lab12.txt explain how to rerun. The bootstrap uses 10,000 replicates and seed 2513.')
for e in log:
 story.append(PageBreak());story.append(Paragraph(f'Task {e["task"]} {e["title"].rstrip("?")}',styles['Heading1']))
 for key,title in [('original_prompt','Original prompt'),('original_ai_output','Original AI response'),('verification_and_answers','Verification and answers'),('corrected_prompt','Corrected prompt'),('corrected_ai_output','Corrected AI response')]:
  heading(title);p(e[key])
story.append(PageBreak());story.append(Paragraph('Supporting figures',styles['Heading1']))
heading('Tasks 2 and 3: site comparison and department means');chart('task02_monthly.png');chart('task03_departments.png')
story.append(PageBreak());heading('Task 5: one board figure with three distribution summaries');chart('task05_board.png',480)
p(log[4]['corrected_ai_output'])
heading('Task 6: age groups');chart('task06_age.png')
story.append(PageBreak());heading('Task 7: retain the plausible right tail');chart('task07_distribution.png')
heading('Sensitivity of unadjusted DiD')
sens=pd.read_csv(ROOT/'dataset/sensitivity_comparison.csv');sens['DiD_minutes']=sens.DiD_minutes.round(3);table(sens.rename(columns={'cohort':'Cohort','n':'Visits','DiD_minutes':'DiD (min)'}))
p('The 999-code decision materially affects the unadjusted estimate. Obtain confirmation from the data owner before relying on the primary analysis for operational decisions. Excluding real long waits to improve the mean would change the target population.')
story.append(PageBreak());story.append(Paragraph('Supporting numerical evidence',styles['Heading1']))
df=pd.read_csv(ROOT/'dataset/hospital_wait_times_cleaned.csv')
heading('Task 3: department mix')
t=pd.read_csv(ROOT/'dataset/department_comparison.csv');t=t[['department','before_mean','after_mean','before_share_pct','after_share_pct']].round(2);t.columns=['Department','Before mean','After mean','Before %','After %'];table(t)
heading('Task 4: satisfaction response coverage')
t=pd.read_csv(ROOT/'dataset/satisfaction_missingness.csv').round(3);t.columns=['Wait group','All visits','Score n','Mean score','Missing %'];table(t)
heading('Task 6: wait and age by triage level')
t=df.groupby('triage_level').agg(n=('visit_id','size'),mean_wait=('wait_minutes','mean'),median_wait=('wait_minutes','median'),mean_age=('age','mean')).reset_index().round(2);t.columns=['Triage','Visits','Mean wait','Median wait','Mean age'];table(t)
story.append(PageBreak());story.append(Paragraph('Outlier and monthly evidence',styles['Heading1']))
q1,q3=df.wait_minutes.quantile([.25,.75]);flag=(df.wait_minutes<q1-1.5*(q3-q1))|(df.wait_minutes>q3+1.5*(q3-q1))
for col in ['department','triage_level']:
 heading('Task 7: IQR flags by '+col.replace('_',' '))
 t=df.assign(flagged=flag).groupby(col).agg(visits=('visit_id','size'),flagged=('flagged','sum'));t['flagged %']=(100*t.flagged/t.visits).round(2);table(t.reset_index())
heading('Task 8: pre-trend and dependence checks')
p('The adjusted pre-July A-minus-B differential linear slope is +0.57 minutes per month (HC3 p=0.467). The six monthly raw gaps range from -5.75 to +6.33 minutes; this noisy, short pre-period does not verify parallel counterfactual trends. Clustering the adjusted regression by calendar date gives an interval of -7.56 to -0.59 minutes, similar to HC3. Only two sites are available, so site-cluster uncertainty cannot be reliably estimated. A clinically meaningful threshold was not supplied; statistical detection alone cannot establish practical value.')
story.append(PageBreak());story.append(Paragraph('Monthly comparison for 2025',styles['Heading1']))
t=pd.read_csv(ROOT/'dataset/monthly_summary.csv');a=t[t.site.eq('Site A')].set_index('date');bb=t[t.site.eq('Site B')].set_index('date')
t=pd.DataFrame({'Month':a.index,'A visits':a.n.values,'A mean':a['mean'].round(2).values,'B visits':bb.n.values,'B mean':bb['mean'].round(2).values});table(t)
p('All waits are in minutes. The companion CSV and notebook also contain the monthly median and 90th percentile. Counts vary by month, and the annual second-half pattern should not be presented as proven recurring seasonality.')
heading('Safe board statement');p(log[7]['corrected_ai_output'])
heading('Submission checklist')
p('The ZIP includes the executed notebook, PDF prompt log, offline HTML, unchanged source dataset, audit tables, figures, dependency list and report-generation script. Submit the ZIP to GCR and the folder to the section repository under Week_12/24I-2513_DS-B. These uploads have not been performed.')
def footer(canvas,doc):
 canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#536273'));canvas.drawString(54,28,'24I-2513 | DS-B | Lab 12');canvas.drawRightString(558,28,str(doc.page))
SimpleDocTemplate(str(ROOT/'24I-2513_DS-B_Lab12_Report.pdf'),pagesize=(612,792),leftMargin=54,rightMargin=54,topMargin=45,bottomMargin=45,title='Lab 12 Hospital Wait Analysis',author='Muhammad Umar Nadeem').build(story,onFirstPage=footer,onLaterPages=footer)
print('PDF generated')
