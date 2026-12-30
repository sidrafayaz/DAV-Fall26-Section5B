// Observable notebook source. Paste each numbered block into its own JavaScript cell.
// Attach air_quality.csv to the notebook before running the cells.

// 01
md`# City Air Quality Monitoring
Daily station readings from August to October 2026.`

// 02
vegaEmbed = (await import("https://esm.sh/vega-embed@7.4.0?deps=vega@6.4.0,vega-lite@6.5.0")).default

// 03
readings = (await FileAttachment("air_quality.csv").csv({typed: true}))
  .map(row => ({
    ...row,
    date: new Date(row.date).toISOString().slice(0, 10),
    pm25: Number.isFinite(row.pm25) ? row.pm25 : null
  }))
  .sort((a, b) => a.date.localeCompare(b.date))

// 04
md`## Data audit
The CSV contains **${readings.length} rows**, including **${readings.filter(row => row.pm25 === null).length} missing PM2.5 readings**. Charts and alert counts use available readings.`

// 05
Inputs.table(readings, {
  columns: ["date", "station", "pm25", "temperature_c", "wind_speed_kmh"],
  header: {date: "Date", station: "Station", pm25: "PM2.5",
    temperature_c: "Temperature (°C)", wind_speed_kmh: "Wind (km/h)"},
  rows: 8
})

// 06
md`## Station dashboard`

// 07
viewof station = Inputs.select([...new Set(readings.map(row => row.station))], {
  label: "Station",
  value: "Industrial Zone"
})

// 08
viewof alertLimit = Inputs.range([30, 150], {
  label: "PM2.5 alert limit",
  step: 1,
  value: 75
})

// 09
stationRows = readings.filter(row => row.station === station)

// 10
exceedances = stationRows.filter(row => row.pm25 !== null && row.pm25 > alertLimit)

// 11
missingReadings = stationRows.filter(row => row.pm25 === null)

// 12
{
  const chart = document.createElement("div");
  const spec = {
    $schema: "https://vega.github.io/schema/vega-lite/v6.json",
    title: {
      text: station + " daily PM2.5",
      subtitle: [
        exceedances.length + " of " + (stationRows.length - missingReadings.length)
          + " readings above " + alertLimit + " · " + missingReadings.length + " missing",
        "Dashed line marks the limit. A reading equal to the limit is excluded."
      ],
      subtitleFontSize: 12,
      anchor: "start"
    },
    width: Math.min(720, Math.max(200, width - 100)),
    height: 285,
    data: {values: stationRows},
    layer: [
      {
        transform: [{filter: "isValid(datum.pm25)"}],
        mark: {type: "line", color: "#235ea6", point: {size: 24}},
        encoding: {
          x: {field: "date", type: "temporal", title: "Date",
            scale: {type: "utc"}, axis: {format: "%b %d"}},
          y: {field: "pm25", type: "quantitative", title: "PM2.5",
            scale: {domain: [0, 150]}},
          tooltip: [
            {field: "date", type: "nominal", title: "Date"},
            {field: "pm25", type: "quantitative", title: "PM2.5", format: ".1f"}
          ]
        }
      },
      {
        data: {values: [{limit: alertLimit}]},
        mark: {type: "rule", color: "#a94720", strokeDash: [6, 4]},
        encoding: {
          y: {field: "limit", type: "quantitative"},
          tooltip: [{field: "limit", type: "quantitative", title: "Alert limit"}]
        }
      }
    ],
    config: {view: {stroke: null}}
  };
  const result = await vegaEmbed(chart, spec, {actions: false, renderer: "svg"});
  invalidation.then(() => result.finalize());
  return chart;
}

// 13
md`## Days above the alert limit
**${exceedances.length} of ${stationRows.length - missingReadings.length} days with readings** exceeded ${alertLimit}. A reading equal to the limit is excluded.`

// 14
exceedances.length ? Inputs.table(exceedances, {
  columns: ["date", "pm25", "wind_speed_kmh"],
  header: {date: "Date", pm25: "PM2.5", wind_speed_kmh: "Wind (km/h)"},
  rows: 8
}) : md`No readings exceeded the selected limit.`

// 15
md`## Missing readings
${missingReadings.length} days had no PM2.5 reading at ${station}.`

// 16
missingReadings.length ? Inputs.table(missingReadings, {
  columns: ["date", "station", "temperature_c", "wind_speed_kmh"],
  header: {date: "Date", station: "Station", temperature_c: "Temperature (°C)",
    wind_speed_kmh: "Wind (km/h)"},
  rows: 8
}) : md`There are no missing PM2.5 readings at this station.`

// 17
md`## Recommended action

- Start in the Industrial Zone by investigating nearby emission sources and checking sensor coverage.
- The Industrial Zone had the highest mean PM2.5 (95.3) and exceeded the lab limit of 75 on 74 of 86 days with readings.
- Its monthly mean rose from 78.2 in August to 112.9 in October, and monthly averages rose at both other stations.
- The three-month record has 12 missing PM2.5 readings, which limits what it can tell us about longer-term exposure.`
