COMPLETED OBSERVABLE DASHBOARD

OPEN YOUR NOTEBOOK
https://observablehq.com/d/16cc699daa065fb1

The notebook was completed in your signed-in Observable account and run in
Chrome. The attached dataset is air_quality.csv. Its visibility remained
Private; sharing and assignment submission were not changed.

WHAT IS INCLUDED
1. Title and introduction in Markdown.
2. Vega Embed import.
3. CSV loading, normalization, and quality counts: 276 total, 12 missing, 264 valid.
4. Station dropdown with the three stations; initial value Industrial Zone.
5. Alert slider from 30 to 150, step 1, initial value 75.
6. Reactive line chart, selected alert rule, number of distinct observed days
   above the limit, table of those days, and missing-readings table.
7. Five-line recommendation in a Markdown cell.

LOCAL FILES
notebook_cells.js contains all cell source in order for the submission option
allowed by your manual. Markdown cell source is preserved as comments.
cells/ contains each cell separately; .txt files are Markdown cell source.
air_quality_notebook.html is the native Observable Notebook Kit source format,
with one script element per cell and a notebook root. It is NOT the optional
Vega viewer and is not intended to run by double-clicking in a web browser.
Keep the copy of air_quality.csv in this directory with this notebook source.
notebook_link.txt contains the actual notebook URL.

RECREATE IF NEEDED
Create an Observable Notebooks 2.0 notebook and attach air_quality.csv.
Paste the seven files in cells/ into separate cells in numerical order,
choosing Markdown for 01 and 07 and JavaScript for 02 through 06.
Run the cells. Keep the station and limit controls in their own cells so
changing their values reruns the dashboard cell.

LIVE CHECKS PERFORMED
At limit 75: Industrial Zone 74 days and 6 missing readings;
City Center 51 days and 2 missing; Green Park 8 days and 4 missing.
For Green Park at limit 150: 0 days, with an explicit empty-table message.
For Green Park at limit 30: 69 days. Its missing count remains 4.
The chart title, plotted station, alert rule, count, and table updated.
The limit was restored to 75 after these checks. On reload the controls
initialize from source to Industrial Zone and 75.

METHOD
Missing PM2.5 is preserved as null and excluded from exceedance counts.
The comparison is strictly pm25 > alertLimit. Distinct UTC calendar dates
are counted. Lines connect observed values without imputing missing dates.
75 is a threshold selected for the lab, not an asserted legal standard.

SUBMISSION
Use the real notebook URL in your Google Classroom submission comment.
Ensure the instructor can access the notebook before submitting. Include
notebook_cells.js, the CSV, and the other lab files in your ZIP and GitHub folder.

FORMAT REFERENCE
https://observablehq.github.io/notebook-kit/kit
https://observablehq.github.io/notebook-kit/system-guide
