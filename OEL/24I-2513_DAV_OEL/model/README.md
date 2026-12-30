# Related tables and calculated measures

The browser decision system is the delivered interactive BI solution; it does not require Power BI. The optional SQLite model and DAX definitions let another analyst reuse the trusted exports in familiar BI tools.

`dim_feeder` has one record per feeder. It filters `fact_energy_month` and `fact_feeder_month` (feeder × month), `fact_billing_tariff_month` (feeder × month × tariff), `fact_outage` (outage ID), and `field_notes` (source note). Every table retains stable feeder IDs; source-row identifiers support audit lookup. A separate month dimension may filter both monthly facts. Use one-way dimension-to-fact filtering; avoid ambiguous fact-to-fact relationships.

`fact_feeder_month` is the recommended reporting table. Billing is aggregated at its own tariff grain before joining energy. Outage intervals are unioned and split at month boundaries before joining. This avoids multiplying monthly energy by the number of bills or outages.

Run `python model/build_model.py` after the pipeline to rebuild `citylight.sqlite` and `schema.sql`. This database stores the actual exported tables with primary and foreign keys. `v_company_health` and `v_region_health` calculate weighted metrics through real relational joins. SQLite is an optional Python-standard-library analysis artifact, not a web server dependency.

Open `measures.dax` for optional Power BI definitions. Boolean `valid_balance` must be imported as a boolean. Empty numeric fields must remain null; do not replace unknown readings with zero. Ratios use matching denominators. The percentage measures are 0–1 rates in DAX and should be formatted as percentages, whereas the browser JSON uses 0–100 display values.

The web app's scenario layer applies selected options to each feeder, then aggregates under the active region/feeder context. Cash benefit, investment, outage benefit and conditional payback have different units; they must never be added into one unlabeled KPI. The optimizer's explicit weighted objective is a policy choice, not an empirical law.
