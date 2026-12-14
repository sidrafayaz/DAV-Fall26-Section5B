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
