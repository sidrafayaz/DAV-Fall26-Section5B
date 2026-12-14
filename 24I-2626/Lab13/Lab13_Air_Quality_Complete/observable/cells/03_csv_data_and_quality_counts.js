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
