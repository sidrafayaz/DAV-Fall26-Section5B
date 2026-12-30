PRAGMA foreign_keys=ON;

CREATE TABLE dim_feeder ("feeder_id" TEXT,
"feeder_name" TEXT,
"region" TEXT,
"consumer_types" TEXT,
"consumer_count" INTEGER,
"transformer_capacity" TEXT,
"source_row" INTEGER,
"capacity_kva" REAL,
PRIMARY KEY ("feeder_id"));

CREATE TABLE dim_month ("month" TEXT,
"date" TEXT,
"year" INTEGER,
"month_number" INTEGER,
"quarter" INTEGER,
PRIMARY KEY ("month"));

CREATE TABLE dim_tariff ("tariff_category" TEXT,
PRIMARY KEY ("tariff_category"));

CREATE TABLE field_notes ("date" TEXT,
"feeder_name" TEXT,
"note" TEXT,
"source_row" INTEGER,
"feeder_id" TEXT,
PRIMARY KEY ("source_row"),
FOREIGN KEY (feeder_id) REFERENCES dim_feeder(feeder_id));

CREATE TABLE fact_energy_month ("feeder_name" TEXT,
"month" TEXT,
"energy_supplied" REAL,
"energy_billed" REAL,
"energy_unit" TEXT,
"peak_load" REAL,
"load_unit" TEXT,
"source_row" INTEGER,
"feeder_id" TEXT,
"supplied_kwh" REAL,
"billed_kwh" REAL,
"peak_load_kw" REAL,
"quality_flags" TEXT,
"valid_balance" INTEGER,
"unbilled_kwh" REAL,
"loss_pct" REAL,
"loading_pct" REAL,
"recorded_supplied_kwh" REAL,
"memo_correction_factor" REAL,
PRIMARY KEY ("feeder_id","month"),
FOREIGN KEY (feeder_id) REFERENCES dim_feeder(feeder_id),
FOREIGN KEY (month) REFERENCES dim_month(month));

CREATE TABLE fact_billing_tariff_month ("feeder_name" TEXT,
"month" TEXT,
"tariff_category" TEXT,
"amount_billed_rs" INTEGER,
"amount_paid_rs" REAL,
"source_row" INTEGER,
"feeder_id" TEXT,
"payment_known" INTEGER,
"matched_billed_rs" REAL,
"unpaid_rs" REAL,
PRIMARY KEY ("feeder_id","month","tariff_category"),
FOREIGN KEY (feeder_id) REFERENCES dim_feeder(feeder_id),
FOREIGN KEY (month) REFERENCES dim_month(month),
FOREIGN KEY (tariff_category) REFERENCES dim_tariff(tariff_category));

CREATE TABLE fact_outage ("outage_id" TEXT,
"feeder_name" TEXT,
"start_time" TEXT,
"restoration_time" TEXT,
"reported_cause" TEXT,
"source_row" INTEGER,
"feeder_id" TEXT,
"start_time_parsed" TEXT,
"restoration_time_parsed" TEXT,
"cause" TEXT,
"valid_duration" INTEGER,
"duration_hours" REAL,
PRIMARY KEY ("outage_id"),
FOREIGN KEY (feeder_id) REFERENCES dim_feeder(feeder_id));

CREATE TABLE fact_feeder_month ("feeder_id" TEXT,
"month" TEXT,
"supplied_kwh" REAL,
"billed_kwh" REAL,
"peak_load_kw" REAL,
"unbilled_kwh" REAL,
"loss_pct" REAL,
"loading_pct" REAL,
"valid_balance" INTEGER,
"quality_flags" TEXT,
"amount_billed_rs" INTEGER,
"amount_paid_rs" REAL,
"matched_billed_rs" REAL,
"unpaid_rs" REAL,
"known_payment_rows" INTEGER,
"payment_rows" INTEGER,
"collection_pct" REAL,
"outage_hours" REAL,
"overload_outage_hours" REAL,
"recorded_overload_hours" REAL,
"outage_count" INTEGER,
"unknown_duration_count" INTEGER,
PRIMARY KEY ("feeder_id","month"),
FOREIGN KEY (feeder_id) REFERENCES dim_feeder(feeder_id),
FOREIGN KEY (month) REFERENCES dim_month(month));

CREATE VIEW v_company_health AS
SELECT
 SUM(CASE WHEN valid_balance THEN supplied_kwh END) AS matched_supplied_kwh,
 SUM(CASE WHEN valid_balance THEN billed_kwh END) AS matched_billed_kwh,
 SUM(unbilled_kwh) AS unbilled_kwh,
 100.0*SUM(unbilled_kwh)/NULLIF(SUM(CASE WHEN valid_balance THEN supplied_kwh END),0) AS loss_pct,
 SUM(amount_billed_rs) AS issued_rs,
 SUM(amount_paid_rs) AS observed_paid_rs,
 100.0*SUM(amount_paid_rs)/NULLIF(SUM(matched_billed_rs),0) AS collection_pct,
 SUM(unpaid_rs) AS observed_payment_gap_rs,
 SUM(outage_hours) AS known_union_outage_hours,
 SUM(unknown_duration_count) AS unknown_duration_events
FROM fact_feeder_month;
CREATE VIEW v_region_health AS
SELECT d.region,
 COUNT(DISTINCT d.feeder_id) AS feeders,
 100.0*SUM(f.unbilled_kwh)/NULLIF(SUM(CASE WHEN f.valid_balance THEN f.supplied_kwh END),0) AS loss_pct,
 100.0*SUM(f.amount_paid_rs)/NULLIF(SUM(f.matched_billed_rs),0) AS collection_pct,
 SUM(f.outage_hours) AS known_union_outage_hours
FROM dim_feeder d JOIN fact_feeder_month f USING(feeder_id) GROUP BY d.region;
