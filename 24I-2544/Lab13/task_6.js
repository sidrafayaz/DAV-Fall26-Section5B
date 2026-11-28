const _16 = async () => {
  const Plot = await import("https://esm.sh/@observablehq/plot");
  return {Plot};
};

const _2 = async function data(FileAttachment) {
  const rows = await FileAttachment("air_quality.csv").csv({typed: true});
  return rows.map((d) => ({
    date: new Date(d.date),
    station: d.station,
    pm25: d.pm25 == null || d.pm25 === "" ? null : Number(d.pm25),
    temperature_c: Number(d.temperature_c),
    wind_speed_kmh: Number(d.wind_speed_kmh)
  }));
};

const _3 = function stations(data) {
  return Array.from(new Set(data.map((d) => d.station)));
};

const _4 = function viewof$selectedStation(Inputs, stations) {
  return Inputs.select(stations, {
    label: "Station",
    value: "Industrial Zone"
  });
};

const _5 = function viewof$alertLimit(Inputs) {
  return Inputs.range([30, 150], {
    label: "Alert limit",
    min: 30,
    max: 150,
    step: 1,
    value: 75
  });
};

const _6 = function selectedRows(data, selectedStation) {
  return data
    .filter((d) => d.station === selectedStation)
    .sort((a, b) => a.date - b.date);
};

const _19 = function validSelectedRows(selectedRows) {
  return selectedRows.filter((d) => Number.isFinite(d.pm25));
};

const _8 = function(Plot, alertLimit, validSelectedRows) {
  return Plot.plot({
    width: 900,
    height: 360,
    marginLeft: 65,
    x: {
      type: "time",
      label: "Date"
    },
    y: {
      grid: true,
      label: "PM2.5"
    },
    marks: [
      Plot.ruleY([alertLimit], {
        stroke: "red",
        strokeDasharray: "5,5"
      }),
      Plot.lineY(validSelectedRows, {
        x: "date",
        y: "pm25",
        stroke: "#2563eb"
      }),
      Plot.dot(validSelectedRows, {
        x: "date",
        y: "pm25",
        fill: "#2563eb",
        r: 3,
        tip: true
      })
    ]
  });
};

const _9 = function daysAboveLimit(validSelectedRows, alertLimit) {
  return validSelectedRows.filter((d) => d.pm25 > alertLimit);
};

const _10 = function(html, daysAboveLimit, alertLimit, selectedStation) {
  return html`<h3>${daysAboveLimit.length} days above ${alertLimit} for ${selectedStation}</h3>`;
};

const _11 = function(Inputs, daysAboveLimit) {
  return Inputs.table(
    daysAboveLimit.map((d) => ({
      date: d.date.toISOString().slice(0, 10),
      pm25: d.pm25
    }))
  );
};

const _12 = function missingSelectedRows(selectedRows) {
  return selectedRows
    .filter((d) => d.pm25 == null)
    .map((d) => ({
      date: d.date.toISOString().slice(0, 10),
      station: d.station,
      pm25: "Missing"
    }));
};

const _13 = function(Inputs, missingSelectedRows) {
  return Inputs.table(missingSelectedRows);
};

const _14 = function(html, data) {
  return html`<p>
    <strong>Total rows:</strong> ${data.length}
    &nbsp;&nbsp;
    <strong>Missing PM2.5:</strong> ${data.filter((d) => d.pm25 == null).length}
  </p>`;
};

const _15 = (md) => {
  return md`### Task 7 — Recommendation

Industrial Zone needs action first because it has the highest average PM2.5 level.
It also has the most days above the alert limit and rises from August through October.
PM2.5 generally decreases as wind speed increases, but this relationship does not prove causation.
A limitation is that the dataset covers only three months, three stations, and has missing readings.`;
};

export default function define(runtime) {
  const main = runtime.module();
  const files = [
    {
      name: "air_quality.csv",
      href: "./air_quality.csv",
      mimeType: "text/csv",
      lastModified: 1795687114554,
      size: 10633
    }
  ];

  main.builtin("FileAttachment", runtime.fileAttachments(files));
  main.define("cell 16", [], _16);
  main.define("Plot", ["cell 16"], (_) => _.Plot);
  main.define("data", ["FileAttachment"], _2);
  main.define("stations", ["data"], _3);
  main.define("viewof$selectedStation", ["Inputs", "stations"], _4);
  main.define("selectedStation", ["Generators", "viewof$selectedStation"], (G, _) => G.input(_));
  main.define("viewof$alertLimit", ["Inputs"], _5);
  main.define("alertLimit", ["Generators", "viewof$alertLimit"], (G, _) => G.input(_));
  main.define("selectedRows", ["data", "selectedStation"], _6);
  main.define("validSelectedRows", ["selectedRows"], _19);
  main.define("cell 8", ["Plot", "alertLimit", "validSelectedRows"], _8);
  main.define("daysAboveLimit", ["validSelectedRows", "alertLimit"], _9);
  main.define("cell 10", ["html", "daysAboveLimit", "alertLimit", "selectedStation"], _10);
  main.define("cell 11", ["Inputs", "daysAboveLimit"], _11);
  main.define("missingSelectedRows", ["selectedRows"], _12);
  main.define("cell 13", ["Inputs", "missingSelectedRows"], _13);
  main.define("cell 14", ["html", "data"], _14);
  main.define("cell 15", ["md"], _15);
  return main;
}
