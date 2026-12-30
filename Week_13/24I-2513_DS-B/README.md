# Lab 13 City Air Quality Monitoring

24I-2513 · DS-B

## Run the lab

1. Open each `.vl.json` in the [Vega Editor](https://vega.github.io/editor/) using Vega-Lite mode. The specs embed the supplied CSV records, so they run without a hosted dataset. In Data Viewer, the source contains 276 rows and the plotted reading layers use 264 valid PM2.5 values.
2. Create an [Observable notebook](https://observablehq.com/), attach `air_quality.csv`, then paste the numbered blocks from `24I-2513_DS-B_Lab13.js` into JavaScript cells in order. Each chart displays its takeaway below the title. The dashboard chart updates its takeaway when either control changes.
3. Both GCR and GitHub are required by the manual. The manual prints Week_12 and Lab12 in its folder and ZIP examples even though the task and manual are labeled Lab 13. This package uses Week_13 and Lab13 to match the assignment. Include the Observable notebook link in the GCR submission comment.

## Findings

**Task 1.** The source contains 276 station-day rows covering August 1 to October 31, 2026. PM2.5 is missing in 12 rows (4.35%), leaving 264 available readings. The notebook includes an inspection table for all rows. Each Vega-Lite reading chart filters missing PM2.5 using `isValid(datum.pm25)`.

**Tasks 2–4.** Industrial Zone had the highest overall mean and the most days above 75. Every station's monthly mean increased from August through October.

| Station | Overall mean | August | September | October | Days above 75 | Missing days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Industrial Zone | 95.3 | 78.2 | 96.0 | 112.9 | 74 | 6 |
| City Center | 76.7 | 57.8 | 77.5 | 94.8 | 51 | 2 |
| Green Park | 49.0 | 30.4 | 49.0 | 67.5 | 8 | 4 |

The daily chart connects available observations across missing dates. The horizontal rule at 75 is the lab's alert limit. Days exactly at the limit are excluded from exceedance counts.

**Task 5.** Higher wind speeds coincided with lower PM2.5 within each station. Pearson's r was −0.80 in Industrial Zone, −0.76 in City Center and −0.79 in Green Park. The association does not establish causation because wind, seasonal changes and emissions can vary together.

**Tasks 6–7.** The Observable source includes the station dropdown, the 30–150 alert slider, the reactive chart and both tables. The recommendation prioritizes Industrial Zone and notes the source's limited coverage.
