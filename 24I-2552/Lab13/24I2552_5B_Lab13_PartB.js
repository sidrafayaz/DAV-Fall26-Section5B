// Load the CSV dataset
const data = await FileAttachment("air_quality.csv").csv({typed: true});
display(data);
display(Inputs.table(data));

// Task 6.1: Station dropdown
const station = view(Inputs.select(["Industrial Zone", "City Center", "Green Park"], {label: "Select Station"}));

// Task 6.2: Alert limit slider
const limit = view(Inputs.range([30, 150], {label: "Alert Limit", value: 75, step: 1}));

// Data preprocessing for Tasks 6.3 to 6.6
const selected = data.filter(d => d.station === station);
const valid = selected.filter(d => d.pm25 != null && Number.isFinite(d.pm25));
const above = valid.filter(d => d.pm25 > limit);
const missing = selected.filter(d => d.pm25 == null || !Number.isFinite(d.pm25));

// Task 6.3: Interactive line chart
display(Plot.plot({
  title: "Daily PM2.5 - " + station,
  width: 900,
  height: 350,
  y: {label: "PM2.5", grid: true},
  x: {label: "Date"},
  marks: [
    Plot.lineY(valid, {x: d => new Date(d.date), y: "pm25", stroke: "steelblue"}),
    Plot.ruleY([limit], {stroke: "red", strokeDasharray: "5,5"}),
    Plot.dot(above, {x: d => new Date(d.date), y: "pm25", fill: "red", tip: true})
  ]
}));

// Task 6.4: Number of days above the selected limit
display("Days above alert limit: " + above.length);

// Task 6.5: Table of days above the selected limit
display("Days exceeding the alert limit");
display(Inputs.table(above));

// Task 6.6: Table of missing readings for the selected station
display("Missing PM2.5 readings");
display(Inputs.table(missing));

/* Task 7: Recommend Action (Markdown cell in Observable)
The Industrial Zone needs action first because it has the highest average PM2.5.
The daily readings frequently exceed the alert limit of 75.
Pollution increased across all stations from August to October.
Higher wind speeds are associated with lower pollution, but this does not prove causation.
One limitation is that the dataset contains missing readings.
*/
