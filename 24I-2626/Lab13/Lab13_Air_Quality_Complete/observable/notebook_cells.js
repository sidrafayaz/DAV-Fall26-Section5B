// CITY AIR QUALITY MONITORING - COMPLETED OBSERVABLE NOTEBOOK
// Live notebook: https://observablehq.com/d/16cc699daa065fb1
// This file contains every cell in order. Markdown cells are comments.
// Attach air_quality.csv and paste each cell separately when recreating.

// CELL 1 - Title and introduction (Markdown)
// # City Air Quality Monitoring
// 
// Lab 13 — Tasks 6 and 7
// 
// Choose a station and change the alert limit to explore daily PM2.5. Missing readings are listed separately and excluded from exceedance counts. The dataset is fictional practice data for August–October 2026.

// CELL 2 - Vega Embed library (JavaScript)
import vegaEmbed from "npm:vega-embed@7";

// CELL 3 - CSV data and quality counts (JavaScript)
const rawData = await FileAttachment("air_quality.csv").csv({typed: true});

const data = rawData.map(r => ({
  ...r,
  date: r.date instanceof Date ? r.date : new Date(r.date),
  pm25: r.pm25 === null || r.pm25 === undefined || r.pm25 === ""
    ? null : Number(r.pm25),
  temperature_c: Number(r.temperature_c),
  wind_speed_kmh: Number(r.wind_speed_kmh)
}));

display({
  totalRows: data.length,
  missingPM25: data.filter(r => !Number.isFinite(r.pm25)).length,
  validPM25: data.filter(r => Number.isFinite(r.pm25)).length
});

// CELL 4 - Station dropdown (JavaScript)
const station = view(Inputs.select(
  ["Industrial Zone", "City Center", "Green Park"],
  {label: "Station", value: "Industrial Zone"}
));

// CELL 5 - Alert-limit slider (JavaScript)
const alertLimit = view(Inputs.range([30, 150], {
  label: "PM2.5 alert limit", step: 1, value: 75
}));

// CELL 6 - Reactive chart count and tables (JavaScript)
const stationRows = data.filter(r => r.station === station)
  .sort((a, b) => a.date - b.date);
const validRows = stationRows.filter(r => Number.isFinite(r.pm25));

const dashboardSpec = {
  $schema: "https://vega.github.io/schema/vega-lite/v6.json",
  title: `${station}: daily PM2.5 (alert limit ${alertLimit})`,
  width: 700,
  height: 320,
  layer: [
    {
      data: {values: validRows},
      mark: {type: "line", color: "#0072b2", point: {size: 35}},
      encoding: {
        x: {field: "date", type: "temporal", title: "Date",
            scale: {type: "utc"}, axis: {format: "%d %b"}},
        y: {field: "pm25", type: "quantitative", title: "PM2.5",
            scale: {zero: true}},
        tooltip: [
          {field: "date", type: "temporal", title: "Date", format: "%Y-%m-%d"},
          {field: "station", type: "nominal", title: "Station"},
          {field: "pm25", type: "quantitative", title: "PM2.5", format: ".1f"}
        ]
      }
    },
    {
      data: {values: [{limit: alertLimit}]},
      mark: {type: "rule", color: "#b22222", strokeWidth: 2, strokeDash: [7, 4]},
      encoding: {
        y: {field: "limit", type: "quantitative"},
        tooltip: [{field: "limit", type: "quantitative", title: "Selected alert limit"}]
      }
    }
  ]
};

const chartContainer = document.createElement("div");
const embeddedChart = await vegaEmbed(chartContainer, dashboardSpec, {
  mode: "vega-lite", renderer: "svg", actions: true
});
invalidation.then(() => embeddedChart.view.finalize());
display(chartContainer);

const aboveLimitRows = validRows.filter(r => r.pm25 > alertLimit);
const daysAboveLimit = new Set(aboveLimitRows.map(
  r => r.date.toISOString().slice(0, 10)
)).size;

display(md`**${station}: ${daysAboveLimit} observed days above ${alertLimit}.**
Missing PM2.5 readings are excluded. The limit of 75 is chosen for this lab.`);

display(md`### Days above the selected limit`);
display(Inputs.table(aboveLimitRows.map(r => ({
  date: r.date.toISOString().slice(0, 10),
  station: r.station,
  pm25: r.pm25,
  temperature_c: r.temperature_c,
  wind_speed_kmh: r.wind_speed_kmh
})), {columns: ["date", "station", "pm25", "temperature_c", "wind_speed_kmh"]}));
if (aboveLimitRows.length === 0) display("No valid readings exceed the selected limit.");

const missingRows = stationRows.filter(r => !Number.isFinite(r.pm25));
display(md`### Missing readings for ${station}: ${missingRows.length}`);
display(Inputs.table(missingRows.map(r => ({
  date: r.date.toISOString().slice(0, 10),
  station: r.station,
  pm25: "Missing",
  temperature_c: r.temperature_c,
  wind_speed_kmh: r.wind_speed_kmh
})), {columns: ["date", "station", "pm25", "temperature_c", "wind_speed_kmh"]}));
if (missingRows.length === 0) display("No missing PM2.5 readings for this station.");

// CELL 7 - Recommendation (Markdown)
// ## Recommendation
// 
// Industrial Zone should receive action first, including investigation of local emission sources.  
// It has the highest average PM2.5 at 95.28 and 74 observed days above the lab alert limit of 75.  
// Its monthly average increased from 78.18 in August to 112.86 in October.  
// Higher wind speeds are associated with lower PM2.5, but this does not establish causation.  
// The fictional dataset covers only three months and three stations and contains 12 missing PM2.5 readings.

