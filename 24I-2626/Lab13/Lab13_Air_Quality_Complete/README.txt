LAB 13 CITY AIR QUALITY MONITORING

START HERE
1. Keep air_quality.csv in this folder. It is an unchanged copy of your dataset.
2. For the quickest Vega Editor run, open vega_editor_ready/all_tasks_embedded.vl.json
   in a text editor, copy everything, and paste into https://vega.github.io/editor/.
   Select Vega-Lite mode. This convenience version embeds the data so it works
   without uploading the CSV. Scroll to see all five tasks.
3. The six main files in vega_lite/ read air_quality.csv rather than embedding it.
   Their URL is resolved from the hosting page. Use the viewer below, served
   from this package's root, or replace data.url with your GitHub Raw CSV URL
   when using the online Vega Editor. A Windows filesystem path will not work.

LOCAL VIEWER FOR THE CSV-LINKED FILES
Open a terminal in this folder and run:
    python -m http.server 8000
Then visit http://localhost:8000/vega_viewer.html.
Python must be installed and available as python. VS Code Live Server from
this folder is an alternative. Internet is needed for Vega's CDN libraries.
Do not double-click the viewer: browsers may block local CSV/JSON fetches.

PART A VEGA-LITE
task1_data_check.vl.json: total 276, missing PM2.5 12, valid 264.
Inspect original records in Data Viewer; processed dataset names can vary.
task2_station_averages.vl.json: descending station averages with tooltips.
task3_daily_trend.vl.json: all-station daily lines plus alert rule at 75.
task4_monthly_averages.vl.json: side-by-side monthly station averages.
task5_wind_scatter.vl.json: wind speed against PM2.5, colored by station.
all_tasks.vl.json: all five views in one specification.
For Tasks 2-5, missing PM2.5 is excluded using isValid(datum.pm25).
Missing dates are not imputed; a line segment between observations does not
mean a reading exists on every intervening date.
See lab_answers.txt for the written answers and results/ for computed tables.

PART B OBSERVABLE COMPLETED
Your notebook is ready at:
https://observablehq.com/d/16cc699daa065fb1
The CSV, controls, chart, count, both tables, and recommendation were added
and run in Chrome. See observable/README.txt for live checks and the files.
Its visibility remains Private; share with your instructor as required.
observable/notebook_cells.js is the complete source code for submission.
observable/air_quality_notebook.html is the native notebook source format.

SUBMISSION
Both Google Classroom and GitHub are required by the manual.
Keep the CSV, specifications, notebook cell code, and written findings together.
The manual permits all notebook cell code in order as a .js file, but also
requires a notebook link in the Google Classroom submission comment.
The completed notebook link is saved in observable/notebook_link.txt.
Your roll number and section were not supplied. Rename the submission folder
and ZIP with your actual details. The manual is titled Lab 13 but says
Week_12/RollNumber_Section and RollNumber_Section_Lab12.zip. Confirm that naming
mismatch with your instructor rather than assuming a corrected week number.
The online notebook is complete. No GitHub push or Google Classroom submission has been made.

VERIFICATION
See verification.txt for checks and remaining browser validation limits.

TECHNICAL REFERENCES
https://vega.github.io/vega-lite/usage/embed.html
https://vega.github.io/vega-lite/docs/layer.html
https://vega.github.io/vega-lite/docs/timeunit.html
https://observablehq.github.io/notebook-kit/system-guide
